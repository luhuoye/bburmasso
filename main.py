import sys,os,json,subprocess,hashlib,base64
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='--worker':
    try:
        mode=sys.argv[2]; args=sys.argv[3:]
        if mode=='generate':
            import generate;generate.run(args[0],int(args[1]))
        elif mode=='recognize':
            import recognize
            Path(args[1]).write_text(json.dumps(recognize.recognize(args[0]),ensure_ascii=False),encoding='utf-8')
        elif mode=='score':
            import score
            Path(args[2]).write_text(json.dumps(score.run(args[0],args[1])),encoding='utf-8')
    except Exception:
        import traceback,tempfile
        Path(tempfile.gettempdir(),'bburmasso-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        sys.exit(1)
    sys.exit(0)
from PySide6.QtWidgets import *
from PySide6.QtGui import QPixmap,QIcon
from PySide6.QtCore import QProcess,Qt
from common import BASE
class Window(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('bburmasso 1.0.0');self.resize(1100,720)
        self.setWindowIcon(QIcon(str(BASE/'icon.png')))
        self.proc=None;self.root=None;self.results={};self.pending=None
        tabs=QTabWidget();self.setCentralWidget(tabs)
        gen=QWidget();g=QVBoxLayout(gen);tabs.addTab(gen,'数据合成')
        import multiprocessing
        try:
            import psutil
            ram=psutil.virtual_memory().total/1024**3
        except ImportError:
            ram=0
        cpu=os.cpu_count() or 1
        limit=1000 if ram and ram<8 else 5000 if ram and ram<16 else 10000
        g.addWidget(QLabel(f'逻辑处理器：{cpu}；内存：{ram:.1f} GB。建议每批 1165–{max(1165,limit)} 张；需预留磁盘空间。'))
        self.count=QSpinBox();self.count.setRange(1165,max(1165,limit));self.count.setValue(1165);g.addWidget(self.count)
        b=QPushButton('选择新建批次目录并生成');g.addWidget(b);b.clicked.connect(self.generate)
        g.addWidget(QLabel('先生成1165个命名字形参考图；盲测图片使用随机编号。支持基础排版与图像扰动。'))
        self.genlog=QLabel();g.addWidget(self.genlog);g.addStretch()
        rec=QWidget();r=QVBoxLayout(rec);tabs.addTab(rec,'盲测识别')
        b=QPushButton('选择图片文件夹并识别');r.addWidget(b);b.clicked.connect(self.recognize)
        split=QSplitter();r.addWidget(split)
        self.list=QListWidget();split.addWidget(self.list)
        self.image=QLabel('选择图片');self.image.setAlignment(Qt.AlignCenter);split.addWidget(self.image)
        self.result=QPlainTextEdit();self.result.setReadOnly(True);split.addWidget(self.result)
        self.list.currentTextChanged.connect(self.show_image)
        self.eval=QPushButton('由评测模块评分');r.addWidget(self.eval);self.eval.clicked.connect(self.score)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(110);r.addWidget(self.log)
    def worker(self,mode,args,done):
        if self.proc and self.proc.state()!=QProcess.NotRunning: return
        self.proc=QProcess(self)
        if mode in ('generate','score') and hasattr(self,'env'): self.proc.setProcessEnvironment(self.env)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(lambda:self.log.appendPlainText(bytes(self.proc.readAllStandardOutput()).decode('utf-8','replace')))
        def finish(code,status):
            if code==0: done()
            else: QMessageBox.warning(self,'失败','任务失败。错误日志位于系统临时目录 bburmasso-error.txt，请检查字体。')
        self.proc.finished.connect(finish)
        self.proc.errorOccurred.connect(lambda e:self.log.appendPlainText(str(e)))
        if getattr(sys,'frozen',False): self.proc.start(sys.executable,['--worker',mode,*map(str,args)])
        else: self.proc.start(sys.executable,[str(Path(__file__).resolve()),'--worker',mode,*map(str,args)])
    def key(self):
        password,ok=QInputDialog.getText(self,'批次加密','输入批次密码（评分时需使用相同密码）：',QLineEdit.Password)
        if not ok or not password:return False
        key=base64.urlsafe_b64encode(hashlib.scrypt(password.encode(),salt=b'bburmasso-v1',n=16384,r=8,p=1,dklen=32)).decode()
        from PySide6.QtCore import QProcessEnvironment
        self.env=QProcessEnvironment.systemEnvironment();self.env.insert('BBURMASSO_KEY',key)
        self.env.insert('BBURMASSO_WEIGHTS',json.dumps(getattr(self,'weights',{})))
        return True
    def generate(self):
        if not self.key():return
        folder=QFileDialog.getExistingDirectory(self,'选择批次存放位置')
        if not folder:return
        import uuid
        root=Path(folder)/('batch_'+uuid.uuid4().hex[:8])
        self.worker('generate',[root,self.count.value()],lambda:self.genlog.setText('生成完成：'+str(root)))
    def recognize(self):
        folder=QFileDialog.getExistingDirectory(self,'仅选择 images 图片目录')
        if not folder:return
        import tempfile
        self.out=Path(tempfile.gettempdir())/('bburmasso_'+__import__('uuid').uuid4().hex+'.json')
        self.folder=Path(folder)
        def done():
            self.results=json.loads(self.out.read_text(encoding='utf-8'));self.list.clear()
            self.list.addItems(list(self.results))
        self.worker('recognize',[folder,self.out],done)
    def show_image(self,name):
        if not name:return
        pix=QPixmap(str(self.folder/name))
        self.image.setPixmap(pix.scaled(400,350,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.result.setPlainText(self.results.get(name,''))
    def score(self):
        if not self.results:return
        if not self.key():return
        folder=QFileDialog.getExistingDirectory(self,'评测模块：选择批次根目录')
        if not folder:return
        import tempfile
        out=Path(tempfile.gettempdir())/('score_'+__import__('uuid').uuid4().hex+'.json')
        def done():
            d=json.loads(out.read_text())
            self.weights={k:1+4*v['errors']/max(1,v['characters']) for k,v in d['by_type'].items()}
            QMessageBox.information(self,'评分',f"字符准确率：{d['accuracy']:.2%}\n错误数：{d['errors']}\n本次运行中，下一批生成将提高高错误率类型的采样权重。")
        self.worker('score',[folder,self.out,out],done)
app=QApplication(sys.argv);w=Window();w.show();sys.exit(app.exec())
