"""Fixed-camera real browser capture. No fallback screenshots. Requires Python playwright and a WebGL2-capable Chromium.
Usage: python tools/capture_art.py --out ./visual_review --baseline /path/to/MAP022 --chromium /path/to/chromium
"""
import argparse, functools, http.server, json, os, threading, time, pathlib, contextlib
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=argparse.ArgumentParser(); P.add_argument('--out',default='visual_review');P.add_argument('--baseline');P.add_argument('--chromium');P.add_argument('--only',nargs='+');P.add_argument('--headful',action='store_true');P.add_argument('--software',action='store_true',help='explicit software WebGL; never counts as GPU acceptance');args=P.parse_args();out=pathlib.Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
profile=json.loads((ROOT/'art_profile.snapshot.json').read_text());cameras=profile['cameras'];report={'profile':profile['version'],'resolution':[1440,864],'pixelRatio':1,'softwareRequested':args.software,'status':'NOT_ACCEPTED','runs':[],'vramBytes':None,'note':'WebGL does not expose total VRAM; renderer.info.memory is resource counts only. FPS is static camera forced redraw benchmark, not game simulation.'}
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
@contextlib.contextmanager
def server(root):
 s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)));t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
 try:yield f'http://127.0.0.1:{s.server_port}/index.html'
 finally:s.shutdown();s.server_close();t.join()
def run(browser,root,tag):
 if not (root/'viewer.js').exists():raise FileNotFoundError(root/'viewer.js')
 with server(root) as url:
  page=browser.new_page(viewport={'width':1440,'height':864},device_scale_factor=1);logs=[];page.on('pageerror',lambda e:logs.append({'type':'pageerror','text':str(e)}));page.on('console',lambda m:logs.append({'type':m.type,'text':m.text[:5000]}) if m.type in ('error','warning') else None)
  try:
   page.goto(url,wait_until='domcontentloaded',timeout=60000)
   page.add_style_tag(content='header,footer{display:none!important} body,#viewport{margin:0!important;padding:0!important;width:1440px!important;height:864px!important;min-height:864px!important;max-height:864px!important;overflow:hidden!important} #region-info{display:none!important}')
   page.wait_for_function("typeof active!=='undefined' && (active || !document.querySelector('#error').hidden)",timeout=120000)
   if not page.evaluate('active'):raise RuntimeError(page.locator('#error').inner_text())
   page.evaluate('document.fonts.ready');page.wait_for_load_state('networkidle',timeout=120000)
   gl=page.evaluate('''()=>{let g=renderer.getContext(),e=g.getExtension('WEBGL_debug_renderer_info');return {vendor:e?g.getParameter(e.UNMASKED_VENDOR_WEBGL):g.getParameter(g.VENDOR),renderer:e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER),maxTextureSize:g.getParameter(g.MAX_TEXTURE_SIZE),maxTextureUnits:g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS)} }''')
   report['runs'].append({'version':tag,'device':gl,'views':[]});rec=report['runs'][-1];software=args.software or any(q in gl['renderer'].lower() for q in ['swiftshader','llvmpipe','software','softpipe'])
   for key,a in cameras.items():
    if args.only and key not in args.only:continue
    start=time.perf_counter();view={'camera':key,'parameters':a,'status':'NOT_ACCEPTED'};rec['views'].append(view);before=0 if len(rec['views'])==1 else len(logs)
    try:
     page.evaluate('''a=>{[cx,cz]=a.center==='map'?[m.widthKm/2,m.depthKm/2]:project(a.lon,a.lat);span=a.span;pitch=a.pitch;yaw=a.yaw;mapMode=a.mode;document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('active',b.dataset.mode===mapMode));replan();dirty=true;}''',a)
     page.wait_for_load_state('networkidle',timeout=120000);page.wait_for_function('active && workers===0 && nearLoading.size===0 && !dirty',timeout=120000);page.wait_for_timeout(800);page.wait_for_load_state('networkidle',timeout=120000);page.wait_for_function('active && workers===0 && nearLoading.size===0 && !dirty',timeout=120000)
     view['loadAndSettleSeconds']=round(time.perf_counter()-start,3)
     stats=page.evaluate('''()=>({calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,textures:renderer.info.memory.textures,geometries:renderer.info.memory.geometries,programs:renderer.info.programs.length,failedTiles:failed.size,failedNear:nearFailed.size,politicalLayer:!!politicalLayer,landscapeLayer:!!landscapeLayer,settlementLayer:!!settlementLayer,staticLightSupported:!!staticLight?.supported,relief:detailLayer?.reliefStatus(),detail:politicalLayer?.detailStatus(),contextLost:renderer.getContext().isContextLost()})''');view.update(stats)
     errs=[e for e in logs[before:] if e['type'] in ('pageerror','error')];view['errors']=errs
     if errs or stats['contextLost'] or stats['failedTiles'] or stats['failedNear'] or not all(stats[k] for k in ('politicalLayer','landscapeLayer','settlementLayer')):raise RuntimeError('render/resource error; no accepted screenshot')
     # actual browser screenshot only, not image fallback. Record complete UI-free viewport.
     page.locator('#viewport').screenshot(path=str(out/f'{tag}_{key}.png'),timeout=120000);view['screenshot']=f'{tag}_{key}.png'
     view['redrawBenchmark']=page.evaluate('''()=>new Promise(resolve=>{let n=0,t0=performance.now(),prev=t0,ms=[];const step=t=>{if(n++)ms.push(t-prev);prev=t;dirty=true;if(t-t0<2000)requestAnimationFrame(step);else{ms.sort((a,b)=>a-b);resolve({frames:n-1,seconds:(t-t0)/1000,rafFPS:(n-1)*1000/(t-t0),p95IntervalMs:ms[Math.min(ms.length-1,Math.floor(ms.length*.95))]});}};requestAnimationFrame(step);})''')
     view['status']='SOFTWARE_REVIEW_ONLY' if software else 'CAPTURED_PENDING_HUMAN_REVIEW'
    except Exception as e:view['error']=str(e)[:2000]
   rec['logs']=logs
  except Exception as e:report['runs'].append({'version':tag,'status':'BLOCKED','error':str(e)[:2000],'logs':logs})
  finally:page.close()
try:
 with sync_playwright() as p:
  flags=['--disable-dev-shm-usage','--no-sandbox'];flags+=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] if args.software else []
  browser=p.chromium.launch(executable_path=args.chromium,headless=not args.headful,args=flags)
  probe=browser.new_page();report['webgl2Probe']=probe.evaluate('()=>!!document.createElement("canvas").getContext("webgl2")');probe.close()
  if not report['webgl2Probe']:raise RuntimeError('WebGL2 context creation failed; no real screenshots or performance data generated')
  if args.baseline:run(browser,pathlib.Path(args.baseline).resolve(),'MAP022')
  run(browser,ROOT,'MAP023_RC2');browser.close()
  if args.baseline:
   from PIL import Image, ImageChops, ImageStat
   report['comparisons']=[]
   for key in cameras:
    a=out/f'MAP022_{key}.png';b=out/f'MAP023_RC2_{key}.png'
    if a.is_file() and b.is_file() and all(any(v.get('screenshot')==f.name for r in report['runs'] for v in r.get('views',[])) for f in (a,b)):
     x=Image.open(a).convert('RGB');y=Image.open(b).convert('RGB');d=ImageChops.difference(x,y);report['comparisons'].append({'camera':key,'meanAbsoluteChannelDifference':ImageStat.Stat(d).mean,'interpretation':'change measurement only, not a quality score'})
  if report['runs'] and all(r.get('views') and all(v['status']=='CAPTURED_PENDING_HUMAN_REVIEW' for v in r['views']) for r in report['runs']):report['status']='CAPTURED_PENDING_HUMAN_REVIEW'
except Exception as e:report['blocker']=str(e)[:2000]
finally:
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
