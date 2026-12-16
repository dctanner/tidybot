"""Render V1 guide geometry, Pi/HAT cutaway and rear hatch. Run with .venv."""
from pathlib import Path
import glob
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]; VENDOR=ROOT/'guide/vendor'
HTML='''<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;color:#173e3c;background:#f5f3ec;font:17px system-ui,sans-serif}header{padding:30px 35px 0;font-size:35px;font-weight:660}main{display:flex}article{width:33.333%;padding:0 14px}canvas{width:100%;display:block}h2{font-size:19px;margin:0 16px 5px}p{margin:0 16px;line-height:1.4;font-size:15px}footer{border-top:1px solid #9cafaa;margin:20px 32px;padding-top:12px;font-size:14px}</style><header>TidyBot &nbsp;/&nbsp; V1 · DDSM210 enclosed drive</header><main><article><canvas></canvas><h2>Enclosed wheels</h2><p>The original V1 rim runs straight across both wheels, 24 mm above ground.</p></article><article><canvas></canvas><h2>Drive and two-HAT stack</h2><p>Four shared screws secure both decks. Four printed side clips hold the boards at two 20 mm gaps.</p></article><article><canvas></canvas><h2>Battery exchange</h2><p>Pull the bottom edge out and lift the flap. The two snap-in pivots stay attached to the shelf.</p></article></main><footer>V1 CAD, not a physical build. Wiring, stack height and thermal limits are unqualified. Pack-side leads omitted in the service view.</footer><script type=importmap>{"imports":{"three":"/three.module.min.js","three/addons/":"/"}}</script><script type=module>
import * as T from 'three';import {GLTFLoader} from '/GLTFLoader.js';const v2=await new GLTFLoader().loadAsync('/v2.glb');const h=await(await fetch('/hatch.json')).json();
for(const [i,can] of [...document.querySelectorAll('canvas')].entries()) {const s=new T.Scene();s.background=new T.Color(0xf5f3ec);const m=v2.scene.clone(true);s.add(m); if(i===1){for(const n of ['body_shell','body_front_panel','hw_button'])m.getObjectByName(n).visible=false;}
 if(i==2){const d=m.getObjectByName('battery_hatch'),pin=h.hinge_center_mm,p=new T.Vector3(pin[0]/1000,pin[2]/1000,-pin[1]/1000);d.rotateX(h.door_open_deg*Math.PI/180);d.position.add(p.clone().sub(p.clone().applyQuaternion(d.quaternion)));m.getObjectByName('hw_pack').position.z+=.077;for(const n of ['hw_xt60_pack','lead_pack','lead_pack_pos'])m.getObjectByName(n).visible=false;}
 const r=new T.WebGLRenderer({canvas:can,antialias:true,preserveDrawingBuffer:true});r.setSize(520,515,false);r.setPixelRatio(1.3);r.toneMapping=T.ACESFilmicToneMapping;const c=new T.OrthographicCamera(-.156,.156,.155,-.155,.001,4);if(i!==0){c.zoom=i===1?1.28:1.50;c.updateProjectionMatrix()}let ctr=new T.Vector3(...(i==2?[0,.060,.109]:i===1?[0,.073,.045]:[0,.117,-.012]));c.position.copy(ctr).add(new T.Vector3(...(i==2?[-.46,.21,.56]:i===0?[.85,.09,-.19]:[.58,.35,.50])));c.lookAt(ctr);s.add(new T.HemisphereLight(0xffffff,0xb2b9ad,2.1));for(const [pos,k] of [[[1,3,2],2.4],[[-2,.2,-2],.9]]){let l=new T.DirectionalLight(0xffffff,k);l.position.set(...pos);s.add(l)}r.render(s,c);
}window.done=true;</script>'''
def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('model',type=Path);model=ap.parse_args().model
    paths={'v2.glb':model,'hatch.json':ROOT/'cad/generated/validation/hatch.json'}
    def route(r):
        n=r.request.url.split('/')[-1]
        if not n:r.fulfill(body=HTML,content_type='text/html')
        elif n in paths:r.fulfill(path=paths[n])
        elif n.endswith('.js') and (VENDOR/n).is_file():r.fulfill(path=VENDOR/n,content_type='text/javascript')
        else:r.abort()
    with sync_playwright() as pw:
        exe=sorted(glob.glob(str(Path.home()/'.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1];br=pw.chromium.launch(executable_path=exe,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=br.new_page(viewport={'width':1560,'height':700});pg.route('**/*',route);pg.on('pageerror',lambda e:print(e));pg.goto('http://compact.localhost');pg.wait_for_function('window.done',timeout=60000);pg.screenshot(path=ROOT/'docs/img/pi5-hatch.jpg');br.close()
if __name__=='__main__':main()
