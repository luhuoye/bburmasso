import sys,os,json,subprocess,uuid,tempfile
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='--worker':
    try:
        mode=sys.argv[2];a=sys.argv[3:]
        if mode=='generate':
            import generate;generate.run(a[0],int(a[1]),int(a[2]),json.loads(a[3]))
        elif mode=='recognize':
            import recognize
            Path(a[1]).write_text(json.dumps(recognize.recognize(a[0]),ensure_ascii=False),encoding='utf-8')
        elif mode=='score':
            import score
            Path(a[2]).write_text(json.dumps(score.run(a[0],a[1])),encoding='utf-8')
    except Exception:
        import traceback
        Path(tempfile.gettempdir(),'bburmasso-error.txt').write_text(traceback.format_exc(),encoding='utf-8');sys.exit(1)
    sys.exit(0)
from PySide6.QtWidgets import *
from PySide6.QtGui import QPixmap,QIcon
from PySide6.QtCore import QProcess,Qt
from common import BASE
import psutil
class Window(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('bburmasso 1.0.1');self.resize(1150,760);self.setWindowIcon(QIcon(str(BASE/'icon.png')))
        self.proc=None;self.root=None;self.results={};self.weights={};self.auto=False
        self.home=Path(sys.executable).parent if getattr(sys,'frozen',False) else BASE
        self.png=self.home/'png';self.png.mkdir(parents=True,exist_ok=True)
        tabs=QTabWidget();self.setCentralWidget(tabs)
        gen=QWidget();g=QVBoxLayout(gen);tabs.addTab(gen,'数据合成与自动评测')
        ram=psutil.virtual_memory().total/1024**3;avail=psutil.virtual_memory().available/1024**3;cpu=os.cpu_count() or 1
        cap=0 if avail<4 or cpu<4 else 1 if avail<12 or cpu<8 else 2
        self.cap=cap;self.limit=[1165,5000,20000][cap]
        g.addWidget(QLabel(f'逻辑处理器 {cpu}；总内存 {ram:.1f} GB；可用 {avail:.1f} GB。建议每批不超过 {self.limit} 张（保守估计）。'))
        self.count=QSpinBox();self.count.setRange(1165,self.limit);self.count.setValue(1165);g.addWidget(QLabel('每批图片数量（含1165张基础样本）'));g.addWidget(self.count)
        self.level=QComboBox();self.level.addItems(['基础：轻度变形与模糊','中等：加入噪点、污渍、透印','高级：全部扰动']);self.level.setCurrentIndex(cap)
        for i in range(cap+1,3): self.level.model().item(i).setEnabled(False)
        g.addWidget(QLabel('生成难度'));g.addWidget(self.level)
        self.rounds=QSpinBox();self.rounds.setRange(1,100);self.rounds.setValue(1);g.addWidget(QLabel('自动循环批次数'));g.addWidget(self.rounds)
        b=QPushButton('开始自动生成、识别、评分与调整');g.addWidget(b);b.clicked.connect(self.start)
        self.genlog=QPlainTextEdit();self.genlog.setReadOnly(True);g.addWidget(self.genlog)
        rec=QWidget();r=QVBoxLayout(rec);tabs.addTab(rec,'图片识别测试')
        b=QPushButton('选择图片文件夹并识别');r.addWidget(b);b.clicked.connect(self.manual)
        split=QSplitter();r.addWidget(split);self.list=QListWidget();split.addWidget(self.list)
        self.image=QLabel('选择图片');self.image.setAlignment(Qt.AlignCenter);split.addWidget(self.image)
        self.result=QPlainTextEdit();self.result.setReadOnly(True);split.addWidget(self.result);self.list.currentTextChanged.connect(self.show_image)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(100);r.addWidget(self.log)
        self.tabs=tabs
    def worker(self,mode,args,done):
        if self.proc and self.proc.state()!=QProcess.NotRunning:return
        p=QProcess(self);self.proc=p;p.setProcessChannelMode(QProcess.MergedChannels)
        p.readyReadStandardOutput.connect(lambda:self.log.appendPlainText(bytes(p.readAllStandardOutput()).decode('utf-8','replace')))
        def finish(code,status):
            self.proc=None;p.deleteLater()
            if code==0:done()
            else:
                self.auto=False;QMessageBox.warning(self,'任务失败','请查看临时目录 bburmasso-error.txt。')
        p.finished.connect(finish)
        p.errorOccurred.connect(lambda e:self.log.appendPlainText(str(e)))
        if getattr(sys,'frozen',False):p.start(sys.executable,['--worker',mode,*map(str,args)])
        else:p.start(sys.executable,[str(Path(__file__).resolve()),'--worker',mode,*map(str,args)])
    def start(self):
        if self.proc:return
        self.auto=True;self.left=self.rounds.value();self.n=self.count.value();self.difficulty=self.level.currentIndex();self.nextbatch()
    def nextbatch(self):
        self.root=self.png/('batch_'+uuid.uuid4().hex[:12]);self.genlog.appendPlainText('生成：'+str(self.root))
        self.worker('generate',[self.root,self.n,self.difficulty,json.dumps(self.weights)],lambda:self.recognize(self.root/'images',True))
    def manual(self):
        if self.proc:return
        folder=QFileDialog.getExistingDirectory(self,'选择待识别图片文件夹',str(self.png));
        if folder:self.auto=False;self.recognize(Path(folder),False)
    def recognize(self,folder,automatic):
        self.folder=folder;self.out=Path(tempfile.gettempdir())/('bbur_'+uuid.uuid4().hex+'.json')
        def done():
            self.results=json.loads(self.out.read_text(encoding='utf-8'));self.list.clear();self.list.addItems(list(self.results))
            if automatic:self.evaluate()
        self.worker('recognize',[folder,self.out],done)
    def evaluate(self):
        out=Path(tempfile.gettempdir())/('bbur_score_'+uuid.uuid4().hex+'.json')
        def done():
            d=json.loads(out.read_text());self.weights={k:1+4*v['errors']/max(1,v['characters']) for k,v in d['by_type'].items()}
            self.genlog.appendPlainText(f"准确率 {d['accuracy']:.2%}，错误 {d['errors']}；已调整下一批扰动权重。")
            self.left-=1
            if self.left>0:self.nextbatch()
            else:self.auto=False;self.genlog.appendPlainText('自动流程完成。')
        self.worker('score',[self.root,self.out,out],done)
    def show_image(self,name):
        if not name:return
        pix=QPixmap(str(self.folder/name));self.image.setPixmap(pix.scaled(480,450,Qt.KeepAspectRatio,Qt.SmoothTransformation));self.result.setPlainText(self.results.get(name,''))
app=QApplication(sys.argv);w=Window();w.show();sys.exit(app.exec())
