"use strict";

const $ = (selector) => document.querySelector(selector);
const NS = "http://www.w3.org/2000/svg";
const PHASES = ["warehouse", "pickup", "delivery", "handoff", "return"];
const ROUTE_COLORS = {warehouse: "#5986ed", delivery: "#1caa87", return: "#a486d9"};
const state = {
  world: null, category: "electronics", product: "headphones", house: "H7",
  plan: null, planning: false, completed: false, paused: false, speed: 1,
  actionIndex: 0, elapsed: 0, totalElapsed: 0, lastTime: null, raf: null,
  phase: null, angle: 0, position: {x:85,y:795}, lastUiTime: 0,
};
let robot, robotBody, robotLabel, cargo, parcel, dropRing;
const houseElements = new Map(), warehouseElements = new Map(), routeElements = new Map();
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function svg(tag, attrs = {}, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (parent) parent.append(node);
  return node;
}
function textSvg(parent, x, y, text, attrs = {}) {
  const node = svg("text", {x, y, fill: "#667f85", "font-family": 'Inter,"Segoe UI",Arial,sans-serif', ...attrs}, parent);
  node.textContent = text;
  return node;
}
function icon(name, parent, attrs = {}) {
  const node = svg("svg", {class: "icon", viewBox: "0 0 24 24", ...attrs});
  svg("use", {href: "#i-" + name}, node);
  if (parent) parent.append(node);
  return node;
}
function factChips(facts, className = "state-chips") {
  const wrap = el("div", className);
  facts.forEach(f => wrap.append(el("code", "", f)));
  return wrap;
}
function canChoose() { return !state.planning && (!state.plan || state.completed); }

async function requestJSON(url, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  try {
    const response = await fetch(url, {...options, signal: controller.signal});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "The request could not be completed.");
    return data;
  } catch (error) {
    if (error.name === "AbortError") throw new Error("The server took too long. Check that Flask is running and try again.");
    throw error;
  } finally { clearTimeout(timeout); }
}

function renderCategories() {
  const wrap = $("#categories");
  wrap.replaceChildren();
  for (const w of state.world.warehouses) {
    const button = el("button", "category" + (w.category === state.category ? " selected" : ""));
    button.dataset.category = w.category;
    button.setAttribute("aria-pressed", String(w.category === state.category));
    button.disabled = !canChoose();
    icon(w.icon, button);
    button.append(el("span", "", w.name));
    button.addEventListener("click", () => chooseCategory(w.category));
    wrap.append(button);
  }
}
function chooseCategory(category) {
  if (!canChoose()) return;
  state.category = category;
  state.product = state.world.products.find(p => p.category === category).id;
  renderCategories(); renderProducts(); updateSelections();
}
function renderProducts() {
  const wrap = $("#products");
  wrap.replaceChildren();
  const items = state.world.products.filter(p => p.category === state.category);
  $("#catalogue-count").textContent = items.length + " items";
  for (const p of items) {
    const button = el("button", "product" + (p.id === state.product ? " selected" : ""));
    button.dataset.product = p.id;
    button.setAttribute("aria-pressed", String(p.id === state.product));
    button.disabled = !canChoose();
    const art = el("span", "product-art"); icon(p.icon, art);
    const label = el("span", "product-text");
    label.append(el("span", "product-name", p.name), el("span", "product-origin", p.warehouse + " · 1 item"));
    button.append(art, label, el("span", "product-radio"));
    button.addEventListener("click", () => { if (canChoose()) { state.product = p.id; renderProducts(); updateSelections(); }});
    wrap.append(button);
  }
}
function chooseHouse(house) {
  if (!canChoose()) return;
  state.house = house;
  $("#house-select").value = house;
  updateSelections();
}
function updateSelections() {
  const product = state.world.products.find(p => p.id === state.product);
  const warehouse = state.world.warehouses.find(w => w.id === product.warehouse);
  $("#pickup-name").textContent = warehouse.id + " · " + warehouse.name;
  for (const [id, node] of houseElements) {
    node.classList.toggle("selected", id === state.house);
    node.classList.toggle("disabled", !canChoose());
    node.setAttribute("aria-pressed", String(id === state.house));
    node.setAttribute("aria-disabled", String(!canChoose()));
  }
  for (const [id, node] of warehouseElements) {
    node.classList.toggle("selected", id === product.warehouse);
    node.classList.toggle("disabled", !canChoose());
    node.setAttribute("aria-disabled", String(!canChoose()));
    node.setAttribute("aria-pressed", String(id === product.warehouse));
  }
}
function interactive(node, label, callback) {
  node.setAttribute("role", "button"); node.setAttribute("tabindex", "0");
  node.setAttribute("aria-label", label);
  node.addEventListener("click", callback);
  node.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); callback(); }
  });
}

function drawWorld() {
  const map = $("#world-map");
  const defs = svg("defs", {}, map);
  const pattern = svg("pattern", {id: "map-grid", width: 28, height: 28, patternUnits: "userSpaceOnUse"}, defs);
  svg("circle", {cx: 1, cy: 1, r: .7, fill: "#dce7e8"}, pattern);
  svg("rect", {width:1440, height:880, fill:"#f6fafb"}, map);
  svg("rect", {width:1440, height:880, fill:"url(#map-grid)", opacity:.45}, map);
  svg("rect", {x:40,y:110,width:490,height:648,rx:22,fill:"#edf3f6",stroke:"#d8e4e9","stroke-width":1.5}, map);
  svg("rect", {x:610,y:110,width:790,height:648,rx:22,fill:"#eef5f0",stroke:"#d8e7de","stroke-width":1.5}, map);
  textSvg(map,65,135,"WAREHOUSE DISTRICT",{"font-size":20,"font-weight":700,"letter-spacing":1.2,fill:"#536f7a"});
  textSvg(map,65,155,"6 DEDICATED CATEGORY WAREHOUSES",{"font-size":11,"letter-spacing":1.2,fill:"#92a5ad"});
  textSvg(map,640,135,"GREENFIELD SOCIETY",{"font-size":20,"font-weight":700,"letter-spacing":1.2,fill:"#5a7868"});
  textSvg(map,640,155,"H1–H20  ·  SELECT A HOUSE FOR DELIVERY",{"font-size":11,"letter-spacing":1.2,fill:"#8b9f94"});
  textSvg(map,1370,150,"20 HOMES",{"font-size":12,"text-anchor":"end",fill:"#8b9f94"});

  const roads = svg("g", {"stroke-linecap":"round","stroke-linejoin":"round"}, map);
  for (const edge of state.world.edges) {
    const a = state.world.nodes[edge.from], b = state.world.nodes[edge.to];
    svg("path", {d:`M${a.x} ${a.y}L${b.x} ${b.y}`,fill:"none",stroke:"#d3dfe3","stroke-width":32}, roads);
  }
  for (const edge of state.world.edges) {
    const a = state.world.nodes[edge.from], b = state.world.nodes[edge.to];
    svg("path", {d:`M${a.x} ${a.y}L${b.x} ${b.y}`,fill:"none",stroke:"#e0e8eb","stroke-width":27}, roads);
    svg("path", {d:`M${a.x} ${a.y}L${b.x} ${b.y}`,fill:"none","stroke-width":1.8,class:"road-line"}, roads);
  }
  textSvg(map,560,445,"SERVICE ROAD",{"font-size":10,"text-anchor":"middle","letter-spacing":1,fill:"#97a9af"});
  textSvg(map,985,843,"MAIN CONNECTOR ROAD",{"font-size":11,"text-anchor":"middle","letter-spacing":1.6,fill:"#97a9af"});
  for (let row=0;row<4;row++) {
    textSvg(map,1354,[290,440,590,740][row]-20,"STREET "+(row+1),{"font-size":8,"text-anchor":"end","letter-spacing":.8,fill:"#96aba1"});
  }

  const routeLayer = svg("g", {id:"route-layer","stroke-linecap":"round","stroke-linejoin":"round",fill:"none"}, map);
  for (const phase of ["return","warehouse","delivery"]) {
    routeElements.set(phase, svg("path",{class:"route-path",stroke:ROUTE_COLORS[phase],"stroke-width":7,opacity:0},routeLayer));
  }
  for (const w of state.world.warehouses) drawWarehouse(w, map);
  for (const house of state.world.houses) drawHouse(house, map);

  const base = svg("g", {}, map);
  svg("circle",{cx:85,cy:795,r:37,fill:"#d8eee3",stroke:"#a5cbbb","stroke-width":1.5},base);
  svg("circle",{cx:85,cy:795,r:28,fill:"#eaf7f0",stroke:"#92c5ac","stroke-width":2,"stroke-dasharray":"4 5"},base);
  textSvg(base,85,851,"CHARGING BASE",{"font-size":12,"font-weight":650,"text-anchor":"middle","letter-spacing":1,fill:"#5c8c75"});
  textSvg(base,85,870,"ROBOT ORIGIN",{"font-size":9,"text-anchor":"middle","letter-spacing":1.1,fill:"#92a99f"});
  dropRing = svg("circle",{r:27,fill:"none",stroke:"#21a478","stroke-width":4,class:"drop-ring"},map);
  parcel = svg("g",{visibility:"hidden"},map);
  drawPackage(parcel,0,0,1);
  drawRobot(map);
  $("#map-loading").hidden = true;
}
function drawWarehouse(w, map) {
  const group = svg("g", {class:"warehouse-building map-interactive",transform:`translate(${w.x} ${w.y})`,"data-warehouse":w.id},map);
  const title=svg("title",{},group); title.textContent=w.id+" · "+w.name;
  svg("rect",{x:-83,y:-130,width:166,height:125,rx:12,fill:"none",stroke:w.color,"stroke-width":2.5,"stroke-dasharray":"6 5",class:"selection-outline"},group);
  svg("rect",{x:-68,y:-90,width:149,height:79,rx:7,fill:"#bacbd2",opacity:.3},group);
  svg("rect",{x:-75,y:-98,width:150,height:80,rx:7,fill:"#ffffff",stroke:"#d2dfe4","stroke-width":1},group);
  svg("path",{d:"M-75-98L-61-119H61L75-98Z",fill:w.color,opacity:.85},group);
  for (let x=-47;x<=47;x+=23) svg("path",{d:`M${x}-114l-5 12`,stroke:"#fff","stroke-width":1,opacity:.2},group);
  textSvg(group,-57,-79,w.id,{"font-size":11,"font-weight":700,fill:w.color});
  icon(w.icon,group,{x:40,y:-89,width:19,height:19,color:w.color});
  const names=w.name === "Kitchen appliances" ? ["Kitchen appliances"] : [w.name];
  textSvg(group,0,-54,names[0],{"font-size":w.name.length>15?13:16,"text-anchor":"middle","font-weight":650,fill:"#546d7a"});
  textSvg(group,0,-37,"PICKUP WAREHOUSE",{"font-size":7.5,"letter-spacing":1,"text-anchor":"middle",fill:"#99aab3"});
  svg("rect",{x:-16,y:-30,width:32,height:15,rx:2,fill:"#9fb7c2"},group);
  for (let y=-27;y<-17;y+=4) svg("line",{x1:-13,y1:y,x2:13,y2:y,stroke:"#c1d2d9","stroke-width":1},group);
  svg("path",{d:"M0-15V-2",stroke:"#b6c8d0","stroke-width":12},group);
  svg("circle",{cx:0,cy:0,r:4,fill:w.color,stroke:"white","stroke-width":2},group);
  interactive(group,w.id+" "+w.name+", select category",()=>chooseCategory(w.category));
  warehouseElements.set(w.id,group);
}
function drawHouse(house,map) {
  const roofColors=["#82a3ad","#90aaa4","#849db0","#9eae98","#93a9b5"];
  const group=svg("g",{class:"house-group map-interactive",transform:`translate(${house.x} ${house.y})`,"data-house":house.id},map);
  const title=svg("title",{},group); title.textContent=house.id+" · Greenfield Society";
  svg("rect",{x:-52,y:-119,width:104,height:110,rx:10,fill:"#d8f0e0",stroke:"#2e936c","stroke-width":2,opacity:0,class:"selection-outline"},group);
  svg("rect",{x:-36,y:-77,width:84,height:65,rx:6,fill:"#b5c5bc",opacity:.25},group);
  svg("rect",{x:-43,y:-80,width:86,height:62,rx:5,fill:"#fff",stroke:"#d1ded8","stroke-width":1},group);
  svg("path",{d:"M-49-77L0-113L49-77Z",fill:roofColors[house.col],class:"building-roof"},group);
  svg("path",{d:"M0-108L-41-78",fill:"none",stroke:"#fff",opacity:.18,"stroke-width":2},group);
  textSvg(group,0,-58,house.id,{"font-size":16,"font-weight":700,"text-anchor":"middle",fill:"#56716b"});
  for (const x of [-31,18]) {
    svg("rect",{x,y:-47,width:13,height:15,rx:2,fill:"#c0d9dd",stroke:"#9dbcc2","stroke-width":1},group);
    svg("path",{d:`M${x+6.5}-47v15M${x}-39.5h13`,stroke:"#fff","stroke-width":1},group);
  }
  svg("rect",{x:-7,y:-45,width:14,height:27,rx:3,fill:"#8fa8a0"},group);
  svg("circle",{cx:3,cy:-30,r:1,fill:"#dae8de"},group);
  svg("path",{d:"M0-18V-2",stroke:"#c2d5ca","stroke-width":12},group);
  svg("circle",{cx:0,cy:0,r:3,fill:"#9bbba9",stroke:"#fff","stroke-width":1.5},group);
  const badge=svg("g",{class:"delivered-badge",visibility:"hidden",transform:"translate(34 -94)"},group);
  svg("circle",{r:11,fill:"#269a6b",stroke:"#fff","stroke-width":2},badge);
  svg("path",{d:"M-5 0l3 3 7-7",fill:"none",stroke:"#fff","stroke-width":2,"stroke-linecap":"round","stroke-linejoin":"round"},badge);
  interactive(group,house.id+", select delivery house",()=>chooseHouse(house.id));
  houseElements.set(house.id,group);
}
function drawPackage(parent,x,y,scale) {
  const group=svg("g",{transform:`translate(${x} ${y}) scale(${scale})`},parent);
  svg("rect",{x:-10,y:-9,width:20,height:18,rx:2,fill:"#dfb276",stroke:"#ad7d46","stroke-width":1},group);
  svg("path",{d:"M-10-9L0-13L10-9L0-5Z",fill:"#f0c691",stroke:"#ba8d54","stroke-width":.7},group);
  svg("path",{d:"M0-5V9M-4-11L5-7v6",fill:"none",stroke:"#fce1b8","stroke-width":2},group);
}
function drawRobot(map) {
  robot=svg("g",{class:"robot-group",id:"robot"},map);
  const title=svg("title",{},robot);title.textContent="R-01 delivery robot";
  svg("ellipse",{cx:0,cy:4,rx:23,ry:17,fill:"#1e485c",opacity:.12},robot);
  svg("circle",{r:31,fill:"#3fb894",opacity:.25,class:"robot-glow"},robot);
  robotBody=svg("g",{},robot);
  for (const y of [-20,13]) {
    svg("rect",{x:-13,y,width:27,height:7,rx:3,fill:"#344e59"},robotBody);
    svg("line",{x1:-9,y1:y+3.5,x2:9,y2:y+3.5,stroke:"#708e96","stroke-width":2,class:"wheel-line"},robotBody);
  }
  svg("rect",{x:-18,y:-14,width:38,height:29,rx:9,fill:"#fff",stroke:"#89a9a6","stroke-width":1.5},robotBody);
  svg("rect",{x:3,y:-10,width:13,height:21,rx:5,fill:"#294b50"},robotBody);
  svg("circle",{cx:10,cy:-4,r:2,fill:"#9ef9d8"},robotBody);
  svg("circle",{cx:10,cy:5,r:2,fill:"#9ef9d8"},robotBody);
  svg("path",{d:"M-7-11V-19",stroke:"#5d8a7c","stroke-width":2},robotBody);
  svg("circle",{cx:-7,cy:-19,r:3,fill:"#2aa875",stroke:"#fff","stroke-width":1.5},robotBody);
  cargo=svg("g",{class:"robot-cargo"},robotBody);drawPackage(cargo,-8,0,.75);
  robotLabel=svg("g",{transform:"translate(0 -38)"},robot);
  svg("rect",{x:-21,y:-9,width:42,height:17,rx:5,fill:"#fff",stroke:"#dce6e6","stroke-width":.7},robotLabel);
  textSvg(robotLabel,0,3,"R-01",{"font-size":9,"font-weight":650,"text-anchor":"middle",fill:"#3d6d5f"});
  positionRobot(85,795,0);
}
function positionRobot(x,y,angle) {
  state.position={x,y};
  robot.setAttribute("transform",`translate(${x.toFixed(2)} ${y.toFixed(2)})`);
  robotBody.setAttribute("transform",`rotate(${angle.toFixed(2)})`);
}

function setControls() {
  renderCategories();renderProducts();updateSelections();
  $("#house-select").disabled=!canChoose();
  $("#order-button").disabled=!canChoose() || !state.world;
  $("#order-button span").textContent=state.planning ? "Planning route…" : (state.plan && !state.completed ? "Robot on delivery" : (state.completed ? "Send another order" : "Send robot"));
  $("#play-pause").disabled=!state.plan || state.completed;
  $("#replay").disabled=!state.plan || state.planning;
  $("#play-pause span").textContent=state.paused ? "Resume" : "Pause";
  $("#play-pause use").setAttribute("href",state.paused ? "#i-play" : "#i-pause");
}
async function placeOrder() {
  if (!canChoose()) return;
  const product=state.product, house=state.house;
  $("#form-error").hidden=true;
  state.planning=true; setControls();
  try {
    const plan=await requestJSON("/api/plan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({product,house})});
    state.planning=false;
    startPlan(plan);
  } catch(error) {
    state.planning=false;
    $("#form-error").textContent=error.message.includes("fetch") ? "Cannot reach Flask. Keep the server running, then try again." : error.message;
    $("#form-error").hidden=false; setControls();
  }
}
function routePath(nodes) {
  return nodes.map((id,index)=>{const n=state.world.nodes[id];return `${index ? "L" : "M"}${n.x} ${n.y}`;}).join(" ");
}
function startPlan(plan) {
  cancelAnimationFrame(state.raf);
  Object.assign(state,{plan,completed:false,paused:reducedMotion,actionIndex:0,elapsed:0,totalElapsed:0,lastTime:null,phase:null,angle:0,lastUiTime:0});
  state.product=plan.product.id;state.category=plan.product.category;state.house=plan.house;
  $("#house-select").value=plan.house;
  for (const route of plan.routes) {routeElements.get(route.phase).setAttribute("d",routePath(route.nodes));}
  for (const house of houseElements.values()) house.querySelector(".delivered-badge").setAttribute("visibility","hidden");
  cargo.classList.remove("visible");dropRing.classList.remove("show");parcel.setAttribute("visibility","hidden");
  const base=state.world.nodes[plan.origin];positionRobot(base.x,base.y,0);
  $("#mission-label").textContent="ORDER "+plan.id+" · "+plan.house;
  $("#distance").textContent=plan.metrics.distance+" m";
  $("#action-count").textContent=plan.metrics.actionCount;
  renderPlanner();enterAction();setControls();updateProgress();
  if (window.matchMedia("(max-width: 720px)").matches) {
    $("#map-card").scrollIntoView({behavior:reducedMotion ? "auto" : "smooth",block:"start"});
  }
  if (state.paused) {
    $("#mission-detail").textContent="Reduced motion is enabled. Press Resume to start the robot.";
    $("#map-state").textContent="Paused at base";
    robot.classList.remove("moving","loading");
  } else state.raf=requestAnimationFrame(animate);
}
function setPhase(phase) {
  if (state.phase===phase) return;
  state.phase=phase;
  const phaseIndex=PHASES.indexOf(phase);
  for (const node of document.querySelectorAll(".journey-step")) {
    const index=PHASES.indexOf(node.dataset.phase);
    node.classList.toggle("active",index===phaseIndex);
    node.classList.toggle("done",index<phaseIndex);
  }
  const activeRoute=phase==="pickup"?"warehouse":phase==="handoff"?"delivery":phase;
  for (const [route,node] of routeElements) node.setAttribute("opacity",route===activeRoute ? .9 : .1);
  // Bring the active route above overlapping future/finished routes.
  routeElements.get(activeRoute)?.parentNode.append(routeElements.get(activeRoute));
  const p=state.plan.product.name, w=state.plan.product.warehouse, h=state.plan.house;
  const descriptions={
    warehouse:["Heading to "+w,"Finding your "+p.toLowerCase()+" in its category warehouse.","Travelling to warehouse","Empty · heading to "+w],
    pickup:["Picking up your item",p+" is being loaded at "+w+".","Loading package","Picking up at "+w],
    delivery:["On the way to "+h,"Your "+p.toLowerCase()+" is on board. Follow the robot to your house.","Out for delivery","Carrying item · heading to "+h],
    handoff:["Delivering at "+h,"The robot is placing your "+p.toLowerCase()+" at the doorstep.","At your doorstep","Handing over at "+h],
    return:["Delivered. Heading back to base.","Your item is at "+h+". The robot is returning to its starting position.","Returning to base","Empty · returning to base"],
  };
  const info=descriptions[phase];
  $("#mission-title").textContent=info[0];$("#mission-detail").textContent=info[1];
  $("#map-state").textContent=info[2];$("#robot-status").textContent=info[2];
  $("#robot-substatus").textContent=info[3];
  $("#screen-reader-status").textContent=info[0]+". "+info[1];
}
function enterAction() {
  const action=state.plan.actions[state.actionIndex];
  setPhase(action.phase);
  robot.classList.toggle("moving",action.kind==="move" && !state.paused);
  robot.classList.toggle("loading",action.kind!=="move" && !state.paused);
  $("#current-operator").textContent=action.operator;
  renderCurrentAction(action);
  const active=$("#plan-list .active");if(active)active.classList.remove("active");
  $("#plan-action-"+state.actionIndex)?.classList.add("active");
  updateLivePlanner(action.stateBefore,action.stack);
}
function finishAction(action) {
  if (action.kind==="pick") cargo.classList.add("visible");
  if (action.kind==="deliver") {
    cargo.classList.remove("visible");
    houseElements.get(state.plan.house).querySelector(".delivered-badge").setAttribute("visibility","visible");
    dropRing.classList.remove("show");
  }
  parcel.setAttribute("visibility","hidden");
}
function animate(time) {
  if (state.paused || state.completed || !state.plan) return;
  const dt=state.lastTime===null ? 0 : Math.min(time-state.lastTime,80);
  state.lastTime=time;
  let advance=dt*state.speed;
  while (advance>0 && !state.completed) {
    const action=state.plan.actions[state.actionIndex];
    const remaining=action.duration-state.elapsed;
    const chunk=Math.min(advance,remaining);
    state.elapsed+=chunk;state.totalElapsed+=chunk;advance-=chunk;
    if (state.elapsed>=action.duration) {
      const endpoint=state.world.nodes[action.to];positionRobot(endpoint.x,endpoint.y,state.angle);
      finishAction(action);state.actionIndex++;state.elapsed=0;
      if (state.actionIndex>=state.plan.actions.length) {finishPlan();break;}
      enterAction();
    }
  }
  if (state.completed) return;
  const action=state.plan.actions[state.actionIndex], t=Math.min(state.elapsed/action.duration,1);
  const from=state.world.nodes[action.from], to=state.world.nodes[action.to];
  if (action.kind==="move") {
    const target=Math.atan2(to.y-from.y,to.x-from.x)*180/Math.PI;
    const turn=((target-state.angle+540)%360)-180;
    state.angle+=turn*Math.min(1,dt/110);
    positionRobot(from.x+(to.x-from.x)*t,from.y+(to.y-from.y)*t,state.angle);
  } else {
    positionRobot(to.x,to.y,state.angle);
    parcel.setAttribute("visibility","visible");
    const eased=t*t*(3-2*t);
    const py=action.kind==="pick" ? to.y-45+45*eased : to.y-45*eased;
    const px=action.kind==="pick" ? to.x+6*(1-eased) : to.x;
    parcel.setAttribute("transform",`translate(${px} ${py}) scale(${1+.12*Math.sin(t*Math.PI)})`);
    if (action.kind==="deliver") {
      cargo.classList.remove("visible");
      dropRing.setAttribute("cx",to.x);dropRing.setAttribute("cy",to.y-25);
      dropRing.classList.add("show");
    }
  }
  if (time-state.lastUiTime>120) {updateProgress();state.lastUiTime=time;}
  state.raf=requestAnimationFrame(animate);
}
function updateProgress() {
  const progress=state.plan ? Math.min(1,state.totalElapsed/state.plan.metrics.duration) : 0;
  $("#progress-fill").style.transform=`scaleX(${progress})`;
  $(".progress-track").setAttribute("aria-valuenow",String(Math.round(progress*100)));
  if (!state.completed) $("#completion-status").textContent=state.phase==="return"?"Delivered · returning to base":Math.round(progress*100)+"% of round trip";
}
function finishPlan() {
  state.completed=true;state.paused=false;state.totalElapsed=state.plan.metrics.duration;
  const base=state.world.nodes[state.plan.origin];positionRobot(base.x,base.y,0);
  robot.classList.remove("moving","loading");cargo.classList.remove("visible");
  parcel.setAttribute("visibility","hidden");dropRing.classList.remove("show");
  for(const node of document.querySelectorAll(".journey-step")){node.classList.remove("active");node.classList.add("done");}
  $("#mission-title").textContent="Delivery complete. Robot back at base.";
  $("#mission-detail").textContent=state.plan.product.name+" delivered to "+state.plan.house+". You can place your next order.";
  $("#robot-status").textContent="Robot ready";$("#robot-substatus").textContent="Returned to charging base";
  $("#map-state").textContent="Round trip complete";
  $("#current-operator").textContent="Delivered + RobotAt(BASE) + HandEmpty";
  $("#completion-status").textContent="All goals satisfied";
  $("#screen-reader-status").textContent="Order delivered to "+state.plan.house+". The robot has returned to its origin.";
  $("#plan-list .active")?.classList.remove("active");
  const content=$("#current-action-content");content.replaceChildren(el("p","","Final state: every delivery goal is satisfied."),factChips(state.plan.finalState));
  updateLivePlanner(state.plan.finalState,["Stack empty · all final goals verified"]);
  updateProgress();setControls();
}
function togglePause() {
  if (!state.plan || state.completed) return;
  state.paused=!state.paused;state.lastTime=null;
  if(state.paused){
    cancelAnimationFrame(state.raf);robot.classList.remove("moving","loading");
    $("#map-state").textContent="Journey paused";
  }else{
    const phase=state.phase;state.phase=null;setPhase(phase);enterAction();state.raf=requestAnimationFrame(animate);
  }
  setControls();
}
function renderCurrentAction(action) {
  const content=$("#current-action-content");content.replaceChildren();
  const columns=el("div","action-facts");
  for(const [heading,facts] of [["Preconditions ✓",action.preconditions],["Add effects +",action.addEffects],["Delete effects −",action.deleteEffects]]) {
    const column=el("div");column.append(el("h3","",heading),factChips(facts,"fact-list"));columns.append(column);
  }
  content.append(columns,el("h3","","State before this action"),factChips(action.stateBefore));
}
function outputSection(title,parent) {
  const section=el("section","planner-output-section");section.append(el("h3","",title));parent.append(section);return section;
}
function renderPlanner() {
  if(!state.plan)return;
  const plan=state.plan,out=$("#planner-output");out.replaceChildren();
  const goals=outputSection("Final goals",out);goals.append(factChips(plan.goals));
  const initial=outputSection("Initial state",out);initial.append(factChips(plan.initialState),el("p","",plan.staticFactCount+" static Road facts describe the bidirectional road network."));
  const live=outputSection("Current symbolic state",out);const facts=el("div");facts.id="live-planner-state";live.append(facts);
  const stack=outputSection("Goal stack at this action · top first",out);const frames=el("div","fact-list");frames.id="live-planner-stack";stack.append(frames);
  const sequence=outputSection("Executable plan · "+plan.metrics.actionCount+" actions",out);
  const list=el("ol","plan-list");list.id="plan-list";
  plan.actions.forEach((action,index)=>{const li=el("li");li.id="plan-action-"+index;li.append(el("span","",String(index+1).padStart(2,"0")),el("code","",action.operator));list.append(li);});
  sequence.append(list);
  const trace=outputSection("Goal regression trace",out);trace.append(el("p","","Expand a step to inspect the stack. Missing goals select an operator and push its preconditions before the operator runs."));
  const traceList=el("div","trace-list");
  plan.plannerTrace.forEach((entry,index)=>{
    const details=el("details"),summary=el("summary","",String(index+1).padStart(2,"0")+" · "+entry.text);
    details.append(summary);
    details.addEventListener("toggle",()=>{
      if(details.open && !details.dataset.loaded){const ol=el("ol");entry.stack.forEach(frame=>ol.append(el("li","",frame)));details.append(ol);details.dataset.loaded="true";}
    });traceList.append(details);
  });trace.append(traceList);
  const banner=el("div","validation-banner");icon("check",banner);banner.append(el("span","","Python validated every precondition and replayed the plan: item delivered, hand empty, robot at BASE. Planning time: "+plan.metrics.planningMs+" ms."));out.append(banner);
  const action=plan.actions[state.actionIndex];updateLivePlanner(state.completed?plan.finalState:action.stateBefore,state.completed?["Stack empty · all final goals verified"]:action.stack);
}
function updateLivePlanner(facts,frames) {
  const node=$("#live-planner-state");if(!node)return;
  node.replaceChildren(factChips(facts));
  $("#live-planner-stack").replaceChildren(...frames.map(frame=>el("code","",frame)));
}

async function init() {
  $("#order-button").addEventListener("click",placeOrder);
  $("#house-select").addEventListener("change",event=>chooseHouse(event.target.value));
  $("#play-pause").addEventListener("click",togglePause);
  $("#replay").addEventListener("click",()=>{if(state.plan)startPlan(state.plan);});
  $("#speed-select").addEventListener("change",event=>{state.speed=Number(event.target.value);});
  const dialog=$("#planner-dialog");
  $("#open-planner").addEventListener("click",()=>dialog.showModal());
  $("#close-planner").addEventListener("click",()=>dialog.close());
  dialog.addEventListener("click",event=>{const r=dialog.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();});
  $("#expand-map").addEventListener("click",()=>{
    const expanded=$("#map-card").classList.toggle("expanded");
    $("#expand-map").setAttribute("aria-label",expanded?"Close expanded map":"Expand map");
    $("#expand-map").title=expanded?"Close expanded map":"Expand map";
  });
  $("#zoom-map").addEventListener("click",()=>{
    const zoomed=$("#map-card").classList.toggle("zoomed");
    $("#zoom-map").setAttribute("aria-pressed",String(zoomed));
    $("#zoom-map").setAttribute("aria-label",zoomed?"Fit map":"Zoom map");
    $("#zoom-map").title=zoomed?"Fit entire map":"Zoom map to inspect buildings";
  });
  document.addEventListener("keydown",event=>{if(event.key==="Escape"){
    $("#map-card").classList.remove("expanded");
    $("#expand-map").setAttribute("aria-label","Expand map");$("#expand-map").title="Expand map";
  }});
  // A hidden tab pauses playback instead of finishing the trip off-screen.
  document.addEventListener("visibilitychange",()=>{if(document.hidden && state.plan && !state.completed && !state.paused)togglePause();});
  try {
    state.world=await requestJSON("/api/world");
    for(const house of state.world.houses){const option=el("option","",house.id+" · Greenfield Society");option.value=house.id;$("#house-select").append(option);}
    $("#house-select").value=state.house;
    drawWorld();setControls();
  }catch(error){
    $("#map-loading").textContent="Could not load the map. Keep Flask running and refresh this page.";
    $("#form-error").textContent=error.message;$("#form-error").hidden=false;
  }
}
init();
