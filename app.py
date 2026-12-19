import os, json, secrets, subprocess, threading, time, re, shlex, platform
from pathlib import Path
from functools import wraps
from flask import Flask, request, redirect, url_for, session, jsonify, render_template, flash
from werkzeug.security import generate_password_hash, check_password_hash
import psutil

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv('APPDATA', str(APP_DIR))) / 'MultiCoinWebMiner'
DATA_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = DATA_DIR / 'config.json'
ADMIN_FILE = DATA_DIR / 'admin.json'
LOG_FILE = DATA_DIR / 'miner.log'
COINS = {
 'XMR': {'name':'Monero','algo':'RandomX','hardware':'CPU','miner':'XMRig','note':'CPU 挖矿；也可按所用矿工支持情况配置 GPU。','args':'-o {pool}:{port} -u {wallet} -p {worker} --threads {threads} --cpu-max-threads-hint {cpu_limit} --no-color'},
 'ZEPH': {'name':'Zephyr','algo':'RandomX','hardware':'CPU','miner':'XMRig','note':'RandomX 系列；请确认矿池和矿工版本支持 Zephyr。','args':'-o {pool}:{port} -u {wallet} -p {worker} --threads {threads} --cpu-max-threads-hint {cpu_limit} --no-color'},
 'ETC': {'name':'Ethereum Classic','algo':'Etchash','hardware':'GPU','miner':'lolMiner / GMiner / T-Rex（按兼容性选择）','note':'通常使用 GPU；请自行安装支持当前显卡的矿工。','args':'--algo etchash --pool {pool}:{port} --user {wallet}.{worker}'},
 'RVN': {'name':'Ravencoin','algo':'KawPow','hardware':'GPU','miner':'KawPow 兼容 GPU 矿工','note':'通常使用 GPU；注意显卡显存、功耗和温度。','args':'--algo kawpow --pool {pool}:{port} --user {wallet}.{worker}'},
 'ERG': {'name':'Ergo','algo':'Autolykos','hardware':'GPU','miner':'Autolykos 兼容 GPU 矿工','note':'通常使用 GPU；确认矿工仍支持当前 Autolykos 版本。','args':'--algo autolykos2 --pool {pool}:{port} --user {wallet}.{worker}'},
 'LTC': {'name':'Litecoin','algo':'Scrypt','hardware':'ASIC','miner':'CGMiner / ASIC 网络矿机','note':'实际通常需要 Scrypt ASIC；普通 CPU/GPU 不适合。','args':'-o stratum+tcp://{pool}:{port} -u {wallet} -p {worker}'},
 'DOGE': {'name':'Dogecoin','algo':'Scrypt（常与 LTC 合并挖矿）','hardware':'ASIC','miner':'CGMiner / ASIC 网络矿机','note':'实际通常需要 Scrypt ASIC；普通 CPU/GPU 不适合。','args':'-o stratum+tcp://{pool}:{port} -u {wallet} -p {worker}'},
 'CUSTOM': {'name':'自定义币种','algo':'自定义','hardware':'CPU/GPU/ASIC','miner':'用户指定矿工','note':'填写已安装矿工的程序路径和参数模板。','args':'--pool {pool}:{port} --user {wallet} --pass {worker}'}
}
DEFAULT = {'coin':'XMR','wallet':'','pool':'pool.supportxmr.com','port':3333,'worker':'worker01','miner_path':'','args':COINS['XMR']['args'],'threads':max(1,(os.cpu_count() or 2)//2),'cpu_limit':50,'tls':False,'gpu_enabled':False,'custom_name':'Custom Coin'}
app = Flask(__name__)
app.secret_key = os.getenv('PANEL_SECRET') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
proc = None
proc_lock = threading.Lock()
log_lock = threading.Lock()

def read_json(path, default):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except Exception: return default

def write_json(path, obj):
    tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8'); tmp.replace(path)

def cfg(): return {**DEFAULT, **read_json(CONFIG_FILE, {})}
def admin_data(): return read_json(ADMIN_FILE, {})
def is_running(): return proc is not None and proc.poll() is None

def login_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get('ok'): return redirect(url_for('login'))
        return fn(*a, **kw)
    return wrapped

def append_log(message):
    with log_lock:
        with LOG_FILE.open('a', encoding='utf-8', errors='replace') as f: f.write(message.rstrip()+'\n')

def get_argv(c):
    exe = Path(c['miner_path']).expanduser()
    if not exe.is_file(): raise ValueError('找不到矿工程序，请填写已安装的 .exe 完整路径。')
    values = {'pool':c['pool'], 'port':str(c['port']), 'wallet':c['wallet'], 'worker':c['worker'], 'threads':str(c['threads']), 'cpu_limit':str(c['cpu_limit'])}
    template = c['args'].strip()
    if not template: raise ValueError('矿工参数不能为空。')
    for k,v in values.items(): template = template.replace('{'+k+'}', v)
    if c.get('tls'): template += ' --tls'
    try: args = shlex.split(template, posix=(os.name!='nt'))
    except ValueError as e: raise ValueError('矿工参数格式错误：'+str(e))
    return [str(exe)] + args

@app.after_request
def harden(resp):
    resp.headers['X-Content-Type-Options']='nosniff'; resp.headers['X-Frame-Options']='DENY'; resp.headers['Referrer-Policy']='no-referrer'
    resp.headers['Cache-Control']='no-store'
    return resp

@app.route('/setup', methods=['GET','POST'])
def setup():
    if admin_data(): return redirect(url_for('login'))
    if request.method=='POST':
        username=request.form.get('username','').strip(); password=request.form.get('password','')
        if len(username)<3 or len(password)<10: flash('用户名至少 3 位，密码至少 10 位。')
        else:
            write_json(ADMIN_FILE, {'username':username,'password':generate_password_hash(password)})
            session['ok']=True; return redirect(url_for('dashboard'))
    return render_template('setup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if not admin_data(): return redirect(url_for('setup'))
    if request.method=='POST':
        a=admin_data()
        if request.form.get('username')==a.get('username') and check_password_hash(a.get('password',''),request.form.get('password','')):
            session.clear(); session['ok']=True; return redirect(url_for('dashboard'))
        flash('用户名或密码错误。')
    return render_template('login.html')

@app.route('/logout', methods=['POST'])
@login_required
def logout(): session.clear(); return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard(): return render_template('index.html', cfg=cfg(), coins=COINS, cpu_count=os.cpu_count() or 2, data_dir=str(DATA_DIR))

@app.route('/api/coin/<coin>')
@login_required
def coin_preset(coin):
    key=coin.upper()
    if key not in COINS: return jsonify(error='不支持的币种'),404
    return jsonify({'coin':key, **COINS[key]})

@app.route('/api/config', methods=['GET','POST'])
@login_required
def config_api():
    if request.method=='GET': return jsonify(cfg())
    d=request.get_json(force=True); c=cfg(); coin=str(d.get('coin','XMR')).upper()
    if coin not in COINS: return jsonify(error='未知币种'),400
    wallet=str(d.get('wallet','')).strip(); pool=str(d.get('pool','')).strip(); worker=str(d.get('worker','worker01')).strip()
    try: port=int(d.get('port',3333)); threads=int(d.get('threads',1)); cpu_limit=int(d.get('cpu_limit',50))
    except Exception: return jsonify(error='端口、线程和 CPU 限制必须是整数'),400
    if not wallet or len(wallet)>256: return jsonify(error='请填写有效的钱包/矿工用户名'),400
    if not pool or len(pool)>253 or any(x in pool for x in [' ','/','\\']): return jsonify(error='矿池主机名格式无效'),400
    if not 1<=port<=65535 or not 1<=threads<=(os.cpu_count() or 2) or not 1<=cpu_limit<=100: return jsonify(error='端口、线程或 CPU 限制超出范围'),400
    args=str(d.get('args','')).strip()
    if len(args)>2000: return jsonify(error='参数过长'),400
    c.update(coin=coin,wallet=wallet,pool=pool,port=port,worker=worker[:64] or 'worker01',miner_path=str(d.get('miner_path','')).strip(),args=args,threads=threads,cpu_limit=cpu_limit,tls=bool(d.get('tls')),gpu_enabled=bool(d.get('gpu_enabled')),custom_name=str(d.get('custom_name','Custom Coin'))[:50])
    write_json(CONFIG_FILE,c); return jsonify(ok=True)

@app.route('/api/status')
@login_required
def status():
    global proc
    cpu=psutil.cpu_percent(interval=0.1); mem=psutil.virtual_memory().percent
    try: tail='\n'.join(LOG_FILE.read_text(encoding='utf-8',errors='replace').splitlines()[-250:])
    except Exception: tail=''
    rates=re.findall(r'(?:speed|hashrate)[^\n]*?([0-9]+(?:\.[0-9]+)?\s*[kMGT]?H/s)',tail,re.I)
    return jsonify(running=is_running(),pid=proc.pid if is_running() else None,cpu=cpu,memory=mem,coin=cfg()['coin'],hashrate=rates[-1] if rates else '等待矿工报告',platform=platform.platform())

@app.route('/api/miner/<action>', methods=['POST'])
@login_required
def miner_action(action):
    global proc
    with proc_lock:
        try:
            if action=='stop':
                if is_running(): proc.terminate()
                return jsonify(ok=True,message='已发送停止信号')
            if action not in ('start','restart'): return jsonify(error='未知操作'),404
            if is_running():
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill()
            c=cfg()
            if c['coin'] in ('LTC','DOGE') and not c.get('miner_path'): raise ValueError('LTC/DOGE 通常需要 ASIC 矿机；请配置兼容的矿工程序或设备管理工具。')
            argv=get_argv(c)
            LOG_FILE.parent.mkdir(parents=True,exist_ok=True)
            log=LOG_FILE.open('a',encoding='utf-8',errors='replace',buffering=1)
            append_log('\n=== '+time.strftime('%Y-%m-%d %H:%M:%S')+' | '+c['coin']+' ===')
            proc=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,cwd=str(Path(c['miner_path']).parent),shell=False,creationflags=(subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0))
            return jsonify(ok=True,message='矿工进程已启动',pid=proc.pid)
        except Exception as e: return jsonify(error=str(e)),400

@app.route('/api/logs')
@login_required
def logs():
    try: lines=LOG_FILE.read_text(encoding='utf-8',errors='replace').splitlines()[-160:]
    except Exception: lines=[]
    return jsonify(lines=lines)

if __name__=='__main__':
    import webbrowser, threading as th
    th.Timer(1.2, lambda: webbrowser.open('http://127.0.0.1:8080')).start()
    app.run(host='127.0.0.1',port=8080,debug=False,threaded=True)
