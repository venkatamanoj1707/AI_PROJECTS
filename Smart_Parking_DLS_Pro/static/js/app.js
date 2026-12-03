let scene, camera, renderer, buildings = [];
let latestSlots = [];

async function loadDashboard(){
  const r = await fetch("/api/dashboard");
  const d = await r.json();
  latestSlots = d.slots;
  updateStats(d.stats);
  renderSlots(d.slots);
  renderChart(d.history);
  build3D(d.slots);
}

function updateStats(s){
  document.getElementById("total").textContent=s.total;
  document.getElementById("occupied").textContent=s.occupied;
  document.getElementById("available").textContent=s.available;
  document.getElementById("occupancy").textContent=s.occupancy;
  document.getElementById("meterText").textContent=s.occupancy+"%";
  document.getElementById("meterFill").style.width=s.occupancy+"%";
  const pill=document.getElementById("status");
  pill.textContent=s.status;
  const box=document.getElementById("alertBox");
  if(s.status==="NORMAL"){
    box.innerHTML="<span>✓</span><div><b>System nominal</b><small>Capacity is within the safe operating range.</small></div>";
  }else if(s.status==="WARNING"){
    box.innerHTML="<span>⚠</span><div><b>Occupancy warning</b><small>Parking usage has crossed the 75% warning threshold.</small></div>";
  }else{
    box.innerHTML="<span>!</span><div><b>Capacity attention required</b><small>Parking occupancy is at a critical threshold.</small></div>";
  }
}

function renderSlots(slots){
  const el=document.getElementById("slots");
  el.innerHTML=slots.map(s=>`
    <div class="slot ${s.status}" onclick="toggleSlot('${s.id}')" title="Click to toggle">
      <b>${s.id}</b>
      <small>${s.status.toUpperCase()} · ${s.type.toUpperCase()}</small>
    </div>`).join("");
}

async function toggleSlot(id){
  await fetch(`/api/slot/${id}/toggle`,{method:"POST"});
  toast(`${id} status updated`);
  loadDashboard();
}

async function simulate(){
  const r=await fetch("/api/simulate",{method:"POST"});
  const d=await r.json();
  toast("Simulation: "+d.action);
  loadDashboard();
}

async function runDLS(){
  const depth=Number(document.getElementById("depth").value);
  const preference=document.getElementById("preference").value;
  const start=document.getElementById("start").value;
  const r=await fetch("/api/search",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({depth_limit:depth,preferred:preference,start})});
  const d=await r.json();
  const el=document.getElementById("dlsResult");
  if(d.found){
    el.innerHTML=`<div class="result-found"><div><b>● ${d.path.at(-1)}</b><div class="route">${d.path.join("  →  ")}</div></div><small>${d.nodes_explored} nodes · depth ${d.depth_reached}</small></div>`;
    toast(`DLS found ${d.path.at(-1)} within depth ${depth}`);
  }else{
    el.innerHTML=`<div class="result-empty">✕ ${d.message}<br><small>${d.nodes_explored} nodes explored · max depth ${d.depth_reached}</small></div>`;
    toast("No slot found within depth limit");
  }
}

function renderChart(history){
  const el=document.getElementById("chart");
  if(!history.length){el.innerHTML="";return}
  const max=Math.max(...history.map(x=>x.occupied),1);
  el.innerHTML=history.slice(-12).map(x=>{
    const h=Math.max(4,(x.occupied/max)*190);
    return `<div class="bar" style="height:${h}px" title="${x.created_at}: ${x.occupied} occupied"><span>${x.occupied}</span></div>`;
  }).join("");
}

function build3D(slots){
  const container=document.getElementById("threeScene");
  if(renderer){renderer.dispose();container.innerHTML=""}
  scene=new THREE.Scene();
  camera=new THREE.PerspectiveCamera(42,container.clientWidth/container.clientHeight,.1,1000);
  camera.position.set(9,7,11); camera.lookAt(0,1.4,0);
  renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.setSize(container.clientWidth,container.clientHeight);
  renderer.shadowMap.enabled=true;
  container.appendChild(renderer.domElement);

  scene.add(new THREE.AmbientLight(0x6b7cff,.7));
  const key=new THREE.DirectionalLight(0x66eaff,2.5); key.position.set(5,10,8); key.castShadow=true; scene.add(key);
  const fill=new THREE.PointLight(0x8d6cff,20,20); fill.position.set(-5,3,-3); scene.add(fill);

  const floorMat=new THREE.MeshStandardMaterial({color:0x0c1327,metalness:.6,roughness:.35});
  const roadMat=new THREE.MeshStandardMaterial({color:0x161d32,metalness:.2,roughness:.8});
  const freeMat=new THREE.MeshStandardMaterial({color:0x39f2a1,emissive:0x39f2a1,emissiveIntensity:1.4,metalness:.4,roughness:.25});
  const busyMat=new THREE.MeshStandardMaterial({color:0xff557f,emissive:0xff174f,emissiveIntensity:1.2,metalness:.4,roughness:.25});

  for(let floor=0;floor<3;floor++){
    const base=new THREE.Mesh(new THREE.BoxGeometry(8,.22,5.3),floorMat);
    base.position.y=floor*1.8; base.receiveShadow=true; scene.add(base);
    for(let i=0;i<4;i++){
      const s1=slots.find(s=>s.id===`F${floor+1}-A-${i+1}`);
      const s2=slots.find(s=>s.id===`F${floor+1}-B-${i+1}`);
      addCar(s1, -2.7+i*1.75, floor*1.8+.35, -1.45, freeMat,busyMat);
      addCar(s2, -2.7+i*1.75, floor*1.8+.35, 1.45, freeMat,busyMat);
    }
  }
  const entrance=new THREE.Mesh(new THREE.BoxGeometry(2,.1,5.8),roadMat); entrance.position.set(-5,0,0); scene.add(entrance);
  animate3D();
}

function addCar(slot,x,y,z,freeMat,busyMat){
  const color=slot && slot.status==="occupied"?busyMat:freeMat;
  const car=new THREE.Mesh(new THREE.BoxGeometry(1.05,.3,.62),color);
  car.position.set(x,y+.15,z); car.castShadow=true; scene.add(car);
  const top=new THREE.Mesh(new THREE.BoxGeometry(.52,.18,.48),color);
  top.position.set(x,y+.36,z); scene.add(top);
  buildings.push(car,top);
}

function animate3D(){
  requestAnimationFrame(animate3D);
  if(!renderer)return;
  scene.rotation.y=Math.sin(Date.now()*0.00018)*.05;
  renderer.render(scene,camera);
}
function toast(msg){
  const t=document.getElementById("toast");t.textContent=msg;t.classList.add("show");
  clearTimeout(window._toast);window._toast=setTimeout(()=>t.classList.remove("show"),2300);
}
function toggleFullscreen(){
  if(!document.fullscreenElement) document.documentElement.requestFullscreen();
  else document.exitFullscreen();
}
window.addEventListener("resize",()=>{if(renderer){const c=document.getElementById("threeScene");camera.aspect=c.clientWidth/c.clientHeight;camera.updateProjectionMatrix();renderer.setSize(c.clientWidth,c.clientHeight)}});

loadDashboard();
setInterval(loadDashboard,5000);
