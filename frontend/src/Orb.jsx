import {useEffect,useRef} from 'react'; import * as THREE from 'three'
export default function Orb({score}){
  const el=useRef(), mat=useRef()
  useEffect(()=>{
    let r; try{r=new THREE.WebGLRenderer({alpha:true,antialias:true})}catch{return}
    const box=el.current, scene=new THREE.Scene(), cam=new THREE.PerspectiveCamera(50,1,.1,50); cam.position.z=5
    const n=2600, p=new Float32Array(n*3)
    for(let i=0;i<n;i++){const y=1-2*i/n,q=Math.sqrt(1-y*y),a=i*2.39996,s=i%7?1.7:2.1;p.set([Math.cos(a)*q*s,y*s,Math.sin(a)*q*s],i*3)}
    const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.BufferAttribute(p,3))
    mat.current=new THREE.PointsMaterial({size:.028,color:'#7dd3fc'})
    const pts=new THREE.Points(g,mat.current); scene.add(pts); box.appendChild(r.domElement)
    const size=()=>{r.setSize(box.clientWidth,box.clientHeight);cam.aspect=box.clientWidth/box.clientHeight;cam.updateProjectionMatrix();r.render(scene,cam)}
    size(); addEventListener('resize',size)
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches) r.setAnimationLoop(t=>{pts.rotation.y=t/6000;pts.rotation.x=Math.sin(t/5000)*.3;r.render(scene,cam)})
    return()=>{removeEventListener('resize',size);r.setAnimationLoop(null);g.dispose();r.dispose();r.domElement.remove()}
  },[])
  useEffect(()=>{mat.current?.color.set(score==null?'#7dd3fc':score>=70?'#5eead4':score>=45?'#fbbf24':'#fb7185')},[score])
  return <div ref={el} className="orb" aria-hidden="true"/>
}
