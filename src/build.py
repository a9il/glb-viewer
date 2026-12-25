"""Rebuild the viewer:  python3 build.py ../glb-viewer.html
Downloads pinned three.js and esbuild from npm, checks their hashes, and writes one HTML file.
Linux x64 only (change the esbuild package for other systems)."""
import subprocess,hashlib,base64,sys,os,json,urllib.request,tarfile,io,tempfile
B=os.path.dirname(os.path.abspath(__file__))
D=os.environ.get('VIEWER_DEPS') or tempfile.mkdtemp(prefix='glb-viewer-')
DEPS={
 'three':('https://registry.npmjs.org/three/-/three-0.187.0.tgz','sha512-Qiu7R+Cmh8CstZsY1uJOSWnVlfo7ZtNLV7mF8Jltk3LB3AtDu9cRZlcnRKkAk8Y4z6KKw35z7Y7Urd7jWY8etA=='),
 'esbuild':('https://registry.npmjs.org/@esbuild/linux-x64/-/linux-x64-0.28.2.tgz','sha512-4xTZr1FUmSoQW4XIWmit3tzQrUTZM+N3P0XV8xROKYF50XfI7xeO90+1bZvNwxIufQ9hDQVRJH5YhgPVF8A/HQ==')}
for name,(url,want) in DEPS.items():
    dest=f'{D}/node_modules/{name}'
    if os.path.exists(dest): continue
    data=urllib.request.urlopen(url).read()
    assert 'sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()==want,name+': hash mismatch'
    os.makedirs(D+'/unpack-'+name);tarfile.open(fileobj=io.BytesIO(data)).extractall(D+'/unpack-'+name,filter='data')
    os.makedirs(D+'/node_modules',exist_ok=True);os.rename(D+'/unpack-'+name+'/package',dest)
T=D+'/node_modules/three'
out=sys.argv[1];test=sys.argv[2] if len(sys.argv)>2 else 'false'
subprocess.run([D+'/node_modules/esbuild/bin/esbuild','main.js','--bundle','--minify','--format=iife','--target=es2022','--charset=ascii','--legal-comments=none',f'--define:__TEST__={test}','--define:import.meta.url="https://unused.invalid/"','--outfile='+D+'/out.js','--log-level=warning'],cwd=B,env={**os.environ,'NODE_PATH':D+'/node_modules'},check=True)
js=open(D+'/out.js').read().strip().replace('</script','<\\/script').replace('<!--','<\\!--')
js='/* Includes three.js r187, MIT License, Copyright 2010-2026 three.js authors. Embedded decoders: Draco and Basis Universal (Apache-2.0), meshoptimizer (MIT). */\n'+js
css=open(B+'/style.css').read().strip()
h=lambda s:"'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'"
csp=f"default-src 'none'; script-src {h(js)} 'wasm-unsafe-eval' blob:; worker-src blob:; style-src {h(css)}; img-src blob: data:; connect-src blob: data:; base-uri 'none'; form-action 'none'"
L=T+'/examples/jsm/libs/'
# The Basis transcoder builds call wrappers with new Function(), which the page's CSP forbids.
# Swap both for equivalent closures so 'unsafe-eval' is not needed.
def basis(t):
    def sub(a,b):
        nonlocal t
        assert t.count(a)==1,('transcoder changed',a[:60]);t=t.replace(a,b)
    sub('args.push(invokerFnBody);var invokerFn=newFunc(Function,args)(...closureArgs);',
    'var invokerFn=function(...a){if(a.length!==argCount-2)throwBindingError("function "+humanName+" called with "+a.length+" arguments, expected "+(argCount-2));'
    'var d=needsDestructorStack?[]:null,w=[];if(isClassMethodFunc)w.push(argTypes[1].toWireType(d,this));for(var i=0;i<a.length;++i)w.push(argTypes[i+2].toWireType(d,a[i]));'
    'var rv=cppInvokerFunc(cppTargetFunc,...w);if(needsDestructorStack)runDestructors(d);else for(var i=isClassMethodFunc?1:2;i<argTypes.length;++i){var f=argTypes[i].destructorFunction;if(f!==null)f(w[i-(isClassMethodFunc?1:2)])}'
    'if(returns)return argTypes[0].fromWireType(rv)};')
    sub('params.push(functionBody);var invokerFunction=newFunc(Function,params)(...args);',
    'var invokerFunction=function(obj,func,destructorsRef,p){var a=[];for(var i=0,o=0;i<argCount;++i){a.push(types[i].readValueFromPointer(p+o));o+=types[i].argPackAdvance}'
    'var rv=kind===1?new func(...a):kind===0?func.call(obj,...a):func.call(...a);if(!retType.isVoid)return emval_returnValue(retType,destructorsRef,rv)};')
    return t
def asset(p):
    b=open(p if os.path.isabs(p) else L+p,'rb').read()
    return basis(b.decode()).encode() if p.endswith('basis_transcoder.js') else b
a='\n'.join(f'<script type="application/octet-stream" data-asset="{os.path.basename(p)}">{base64.b64encode(asset(p)).decode()}</script>' for p in('draco/gltf/draco_wasm_wrapper.js','draco/gltf/draco_decoder.wasm','basis/basis_transcoder.js','basis/basis_transcoder.wasm',os.path.join(os.path.dirname(B),'samples','dinosaur.glb')))
p=open(B+'/page.html').read()
for k,v in(('%CSP%',csp),('%CSS%',css),('%ASSETS%',a),('%JS%',js)): p=p.replace(k,v,1)
open(out,'w').write(p);print(out,len(p)//1024,'KB')
