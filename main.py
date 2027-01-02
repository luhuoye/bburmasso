import sys,os,json,uuid,tempfile,shutil
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='--worker':
    if os.environ.get('BBUR_PROGRESS_FILE'):
        sys.stdout=open(os.environ['BBUR_PROGRESS_FILE'],'a',encoding='utf-8',buffering=1)
    try:
        mode=sys.argv[2];a=sys.argv[3:]
        if mode=='generate':
            import generate;generate.run(a[0],int(a[1]),int(a[2]),json.loads(a[3]))
        elif mode=='recognize':
            import recognize
            Path(a[1]).write_text(json.dumps(recognize.recognize(a[0], a[2] if len(a)>2 else None),ensure_ascii=False),encoding='utf-8')
        elif mode=='score':
            import score
            Path(a[2]).write_text(json.dumps(score.run(a[0],a[1])),encoding='utf-8')
            import learn;learn.update(a[0],a[1])
        elif mode=='pdf':
            import fitz
            out=Path(a[1]);out.mkdir(parents=True,exist_ok=True)
            with fitz.open(a[0]) as doc:
                for i,page in enumerate(doc):page.get_pixmap().save(str(out/f'page_{i+1:05}.png'))
    except Exception:
        import traceback
        Path(tempfile.gettempdir(),'bburmasso-error.txt').write_text(traceback.format_exc(),encoding='utf-8');sys.exit(1)
    sys.exit(0)
from PySide6.QtWidgets import *
from PySide6.QtGui import QPixmap,QIcon,QTextDocument
from PySide6.QtCore import QProcess,Qt,QUrl,QTimer,QProcessEnvironment
from common import BASE
import psutil
class Window(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('bburmasso 1.0.4');self.resize(1250,800);self.setWindowIcon(QIcon(str(BASE/'icon.png')))
        self.proc=None;self.root=None;self.results={};self.weights={};self.auto=False;self.pause=False;self.folder=None
        self.home=Path(sys.executable).parent if getattr(sys,'frozen',False) else BASE
        self.png=self.home/'png'
        try:
            self.png.mkdir(parents=True,exist_ok=True)
        except OSError:
            QMessageBox.warning(self,'权限','无法写入安装目录 png，请选择有写入权限的安装位置。')
        tabs=QTabWidget();self.setCentralWidget(tabs)
        gen=QWidget();g=QVBoxLayout(gen);tabs.addTab(gen,'数据合成与自动评测')
        ram=psutil.virtual_memory().available/1024**3;cpu=os.cpu_count() or 1
        cap=0 if ram<4 or cpu<4 else 1 if ram<12 or cpu<8 else 2
        g.addWidget(QLabel(f'逻辑处理器 {cpu}；可用内存 {ram:.1f} GB。难度上限按性能估计。'))
        self.level=QComboBox();self.level.addItems(['简单','基础','中等','高级']);self.level.setCurrentIndex(cap+1)
        for i in range(cap+2,4):self.level.model().item(i).setEnabled(False)
        g.addWidget(QLabel('生成难度'));g.addWidget(self.level)
        g.addWidget(QLabel('批次模式：每批生成后识别、评分并调整下一批'))
        self.rounds=QSpinBox();self.rounds.setRange(1,100);self.rounds.setValue(1);g.addWidget(QLabel('批次数量'));g.addWidget(self.rounds)
        b=QPushButton('开始生成与测试');g.addWidget(b);b.clicked.connect(self.start)
        b=QPushButton('暂停（当前阶段结束后停止）');g.addWidget(b);b.clicked.connect(self.stop)
        self.genprogress=QProgressBar();self.recprogress=QProgressBar()
        g.addWidget(QLabel('当前批次：图片生成'));g.addWidget(self.genprogress)
        g.addWidget(QLabel('当前批次：图片识别'));g.addWidget(self.recprogress)
        self.accuracy=QLabel('识别正确率：—');self.accuracy.setTextFormat(Qt.RichText);g.addWidget(self.accuracy)
        self.genlog=QPlainTextEdit();self.genlog.setReadOnly(True);g.addWidget(self.genlog)
        refresh=QPushButton('更新');g.addWidget(refresh);refresh.clicked.connect(self.refresh_status)
        self.statuslabel=QLabel('状态：空闲');g.addWidget(self.statuslabel)
        self.laststatus='空闲';self.active_progress=None;self.poll_now=None
        rec=QWidget();r=QVBoxLayout(rec);tabs.addTab(rec,'图片识别测试')
        bar=QHBoxLayout();r.addLayout(bar)
        for label,fn in [('选择图片文件夹',self.manual),('选择PDF',self.pdf),('导出当前Word',self.export)]:
            b=QPushButton(label);bar.addWidget(b);b.clicked.connect(fn)
        split=QSplitter();r.addWidget(split);self.list=QListWidget();split.addWidget(self.list)
        self.image=QLabel('选择图片');self.image.setAlignment(Qt.AlignCenter);split.addWidget(self.image)
        self.result=QTextBrowser();split.addWidget(self.result);self.list.currentTextChanged.connect(self.show_image)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(100);r.addWidget(self.log);self.tabs=tabs
    def refresh_status(self):
        if self.poll_now:self.poll_now()
        state=self.proc.state() if self.proc else QProcess.NotRunning
        names={QProcess.NotRunning:'未运行',QProcess.Starting:'启动中',QProcess.Running:'运行中'}
        msg=f'状态：{self.laststatus}；进程：{names.get(state, str(state))}；生成 {self.genprogress.value()}/{self.genprogress.maximum()}；识别 {self.recprogress.value()}/{self.recprogress.maximum()}'
        self.statuslabel.setText(msg);self.genlog.appendPlainText(msg)
    def stop(self):self.pause=True;self.auto=False;self.genlog.appendPlainText('已请求暂停，当前阶段结束后停止。')
    def safe(self):
        if self.pause:return False
        bat=psutil.sensors_battery()
        if bat and not bat.power_plugged and bat.percent<20:
            self.stop();self.genlog.appendPlainText('电量低于20%，停止。');return False
        if psutil.virtual_memory().available<1024**3 or shutil.disk_usage(self.png).free<2*1024**3:
            self.stop();self.genlog.appendPlainText('可用内存或磁盘空间不足，停止。');return False
        return True
    def worker(self,mode,args,done):
        if self.proc:return
        self.laststatus={'generate':'生成图片','recognize':'识别图片','score':'评分','pdf':'转换PDF'}.get(mode,mode);self.statuslabel.setText('状态：'+self.laststatus)
        p=QProcess(self);self.proc=p;p.setProcessChannelMode(QProcess.MergedChannels)
        buffer=['']
        def output():
            buffer[0]+=bytes(p.readAllStandardOutput()).decode('utf-8','replace')
            lines=buffer[0].split('\n');buffer[0]=lines.pop()
            for line in lines:
                if line.startswith('PROGRESS '):
                    try:
                        _,phase,current,total=line.split();bar=self.genprogress if phase=='generate' else self.recprogress
                        bar.setRange(0,int(total));bar.setValue(int(current))
                    except (ValueError,TypeError):self.log.appendPlainText(line)
                elif line:self.log.appendPlainText(line)
        p.readyReadStandardOutput.connect(output)
        progress=Path(tempfile.gettempdir())/('bbur_progress_'+uuid.uuid4().hex+'.txt')
        env=QProcessEnvironment.systemEnvironment();env.insert('BBUR_PROGRESS_FILE',str(progress));p.setProcessEnvironment(env)
        timer=QTimer(self);timer.setInterval(200);offset=[0]
        def poll():
            try:
                if progress.exists():
                    with progress.open('rb') as f:
                        f.seek(offset[0]);data=f.read();offset[0]=f.tell()
                    if data:
                        for line in data.decode('utf-8','replace').splitlines():
                            if line.startswith('PROGRESS '):
                                _,phase,current,total=line.split();bar=self.genprogress if phase=='generate' else self.recprogress
                                bar.setRange(0,int(total));bar.setValue(int(current))
            except (OSError,ValueError):pass
        self.poll_now=poll
        timer.timeout.connect(poll);timer.start()
        def cleanup(*unused):
            poll();self.poll_now=None;timer.stop();timer.deleteLater()
            try:progress.unlink(missing_ok=True)
            except OSError:pass
        p.finished.connect(cleanup)
        def finish(code,status):
            self.proc=None;p.deleteLater()
            if code==0:done()
            else:
                self.auto=False;self.laststatus='失败';self.statuslabel.setText('状态：失败')
                err=Path(tempfile.gettempdir())/'bburmasso-error.txt'
                detail=err.read_text(encoding='utf-8',errors='replace') if err.exists() else f'退出码 {code}'
                self.genlog.appendPlainText(detail);QMessageBox.warning(self,'任务失败',detail)
        
        p.finished.connect(finish)
        def failed(e):
            self.genlog.appendPlainText('进程错误：'+p.errorString())
            self.log.appendPlainText(p.errorString())
            if e==QProcess.FailedToStart:
                self.proc=None;self.auto=False;cleanup();p.deleteLater()
        p.errorOccurred.connect(failed)
        if getattr(sys,'frozen',False):p.start(sys.executable,['--worker',mode,*map(str,args)])
        else:p.start(sys.executable,[str(Path(__file__).resolve()),'--worker',mode,*map(str,args)])
    def start(self):
        if self.proc:return
        self.pause=False;self.auto=True;self.left=self.rounds.value();self.difficulty=self.level.currentIndex()-1;self.nextbatch()
    def nextbatch(self):
        if not self.safe():return
        self.genprogress.setRange(0,100);self.genprogress.setValue(0);self.recprogress.setRange(0,100);self.recprogress.setValue(0)
        self.root=self.png/('batch_'+uuid.uuid4().hex[:12]);n=5000 if (self.png/'coverage_done').exists() else 11650
        self.genlog.appendPlainText(f'第 {self.rounds.value()-self.left+1} 批，生成 {n} 张：'+str(self.root))
        self.worker('generate',[self.root,n,self.difficulty,json.dumps(self.weights)],lambda:self.recognize(self.root/'images',True) if self.safe() else None)
    def manual(self):
        if self.proc:return
        folder=QFileDialog.getExistingDirectory(self,'选择图片文件夹',str(self.png))
        if folder:self.auto=False;self.recognize(Path(folder),False)
    def pdf(self):
        if self.proc:return
        f,_=QFileDialog.getOpenFileName(self,'选择PDF','','PDF (*.pdf)')
        if f:
            out=Path(tempfile.mkdtemp(prefix='bbur_pdf_'));self.worker('pdf',[f,out],lambda:self.recognize(out,False))
    def recognize(self,folder,automatic):
        self.folder=folder;self.out=Path(tempfile.gettempdir())/('bbur_'+uuid.uuid4().hex+'.json')
        def done():
            self.results=json.loads(self.out.read_text(encoding='utf-8'));self.list.clear();self.list.addItems(list(self.results))
            if automatic:self.evaluate()
        self.worker('recognize',[folder,self.out,self.png/'learned.enc'],done)
    def evaluate(self):
        out=Path(tempfile.gettempdir())/('bbur_score_'+uuid.uuid4().hex+'.json')
        def done():
            d=json.loads(out.read_text());self.weights={k:1+4*v['errors']/max(1,v['characters']) for k,v in d['by_type'].items()}
            self.weights['weak_chars']=d.get('weak_chars',{})
            self.genlog.appendPlainText(f"准确率 {d['accuracy']:.2%}，错误 {d['errors']}；已调整下一批权重。")
            self.accuracy.setText(f'识别正确率：<span style="background-color:#fff176;color:#111;font-weight:bold">{d["accuracy"]:.2%}</span>')
            self.left-=1
            if self.auto and self.left>0:self.nextbatch()
            else:self.auto=False;self.laststatus='已完成';self.statuslabel.setText('状态：已完成');self.genlog.appendPlainText('流程停止。')
        self.worker('score',[self.root,self.out,out],done)
    def show_image(self,name):
        if not name or not self.folder:return
        pix=QPixmap(str(self.folder/name));self.image.setPixmap(pix.scaled(480,450,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        d=self.results.get(name,{});self.result.setPlainText(d.get('text',''))
    def export(self):
        name=self.list.currentItem()
        if not name:return
        path,_=QFileDialog.getSaveFileName(self,'导出识别结果','result.docx','Word (*.docx)')
        if path:
            try:
                import documents
                d=self.results[name.text()];documents.export(path,d['size'],d['items'])
            except Exception as e:QMessageBox.warning(self,'导出失败',str(e))
app=QApplication(sys.argv);w=Window();w.show();sys.exit(app.exec())
