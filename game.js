const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];

let mode = "friend", human = "X", difficulty = "easy";
let board = Array(9).fill(null), current = "X", gameOver = false;
let scores = JSON.parse(localStorage.getItem("tttScores") || '{"wins":0,"draws":0,"losses":0}');
let soundOn = true;

function saveScores(){ localStorage.setItem("tttScores", JSON.stringify(scores)); updateHomeStats(); }
function updateHomeStats(){ $("#homeWins").textContent=scores.wins; $("#homeDraws").textContent=scores.draws; $("#homeLosses").textContent=scores.losses; }
function show(id){ $$(".screen").forEach(s=>s.classList.remove("active")); $(id).classList.add("active"); window.scrollTo(0,0); }

function tone(freq=500,duration=.07){
  if(!soundOn) return;
  try {
    const C=window.AudioContext||window.webkitAudioContext, c=new C(),o=c.createOscillator(),g=c.createGain();
    o.frequency.value=freq;o.type="sine";g.gain.setValueAtTime(.035,c.currentTime);g.gain.exponentialRampToValueAtTime(.001,c.currentTime+duration);
    o.connect(g);g.connect(c.destination);o.start();o.stop(c.currentTime+duration);
  } catch(e){}
}

function openSetup(selectedMode){
  mode=selectedMode;
  $("#setupTitle").textContent=mode==="ai"?"Choose your challenge":"Ready for a rematch?";
  $("#aiSetup").style.display=mode==="ai"?"block":"none";
  $("#friendSetup").style.display=mode==="friend"?"block":"none";
  show("#setupScreen");
}
$$(".mode-card").forEach(b=>b.onclick=()=>openSetup(b.dataset.mode));
$("#setupBack").onclick=()=>show("#homeScreen");
$("#homeBtn").onclick=()=>{closeModal();show("#homeScreen");};
$("#gameHomeBtn").onclick=()=>{show("#homeScreen");};
$("#soundBtn").onclick=()=>{soundOn=!soundOn;$("#soundBtn").textContent=soundOn?"♪":"×";};

$$(".side-choice").forEach(b=>b.onclick=()=>{
  $$(".side-choice").forEach(x=>x.classList.remove("selected"));b.classList.add("selected");human=b.dataset.side;
});
$$(".difficulty").forEach(b=>b.onclick=()=>{
  $$(".difficulty").forEach(x=>x.classList.remove("selected"));b.classList.add("selected");difficulty=b.dataset.difficulty;
});

$("#startBtn").onclick=()=>{ startGame(); show("#gameScreen"); };
$("#restartBtn").onclick=startGame;
$("#gameRestartBtn").onclick=startGame;
$("#nextRound").onclick=()=>{closeModal();startGame();};
$("#resultMenu").onclick=()=>{closeModal();show("#homeScreen");};

function startGame(){
  board=Array(9).fill(null);gameOver=false;current="X";
  $("#gameModeLabel").textContent=mode==="ai"?"AI • "+difficulty.toUpperCase():"FRIEND MODE";
  $("#xName").textContent=mode==="ai"?(human==="X"?"You":"AI"):"Player X";
  $("#oName").textContent=mode==="ai"?(human==="O"?"You":"AI"):"Player O";
  render(); updateTurn();
  if(mode==="ai" && human==="O") setTimeout(aiMove,420);
}

function render(){
  const b=$("#board");b.innerHTML="";
  board.forEach((v,i)=>{
    const c=document.createElement("button");c.className="cell"+(v?" filled":"");
    c.setAttribute("role","gridcell");c.setAttribute("aria-label",`Cell ${i+1}`);
    if(v)c.innerHTML=`<span class="${v==="X"?"piece-x":"piece-o"}">${v}</span>`;
    c.onclick=()=>play(i);b.appendChild(c);
  });
  $("#xScore").textContent=`${mode==="ai"&&human==="X"?"You":"X"} • ${getSessionScore("X")} points`;
  $("#oScore").textContent=`${mode==="ai"&&human==="O"?"You":"O"} • ${getSessionScore("O")} points`;
}
const roundScores={X:0,O:0};
function getSessionScore(p){return roundScores[p]||0}

function play(i){
  if(gameOver||board[i]||(mode==="ai"&&current!==human))return;
  board[i]=current;tone(current==="X"?620:420);afterMove();
}
function afterMove(){
  render();
  const result=checkWinner(board);
  if(result){ finish(result);return; }
  if(board.every(Boolean)){finish({draw:true});return;}
  current=current==="X"?"O":"X";updateTurn();
  if(mode==="ai"&&current!==human)setTimeout(aiMove,380);
}
function updateTurn(){
  $("#turnText").textContent=mode==="ai"?(current===human?"Your turn": "AI is thinking…"):`${current}'s turn`;
  $("#playerX").classList.toggle("active",current==="X");$("#playerO").classList.toggle("active",current==="O");
}
function finish(result){
  gameOver=true;
  if(result.draw){
    scores.draws++;saveScores();showResult("Draw Game","The forest stays balanced.","☯",[]);
  } else {
    result.line.forEach(i=>$("#board").children[i].classList.add("win"));
    roundScores[result.winner]=(roundScores[result.winner]||0)+1;render();
    const wonByHuman=mode==="ai"&&result.winner===human;
    if(mode==="ai"){if(wonByHuman)scores.wins++;else scores.losses++;saveScores();}
    const title=mode==="ai"?(wonByHuman?"You Win!":"AI Wins!"):`${result.winner} Wins!`;
    showResult(title,wonByHuman?"A brilliant move through the forest.":"The forest opponent found the path.",result.winner, result.line);
    tone(wonByHuman?850:250,.18);
  }
}
function showResult(title,msg,icon){
  $("#resultTitle").textContent=title;$("#resultMessage").textContent=msg;$("#resultIcon").textContent=icon==="☯"?"◐":icon;
  $("#resultModal").classList.add("show");
}
function closeModal(){$("#resultModal").classList.remove("show");}

function checkWinner(b){
  const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
  for(const line of lines){const [a,c,d]=line;if(b[a]&&b[a]===b[c]&&b[a]===b[d])return{winner:b[a],line};}
  return null;
}

function aiMove(){
  if(gameOver||current===human)return;
  let move;
  if(difficulty==="easy") move=Math.random()<.65?randomMove():bestMove(board,"O");
  else if(difficulty==="medium") move=Math.random()<.35?randomMove():bestMove(board,human==="X"?"O":"X");
  else move=bestMove(board,human==="X"?"O":"X");
  if(move!==undefined){board[move]=current;tone(420);afterMove();}
}
function randomMove(){const a=board.map((v,i)=>v?null:i).filter(v=>v!==null);return a[Math.floor(Math.random()*a.length)];}

function bestMove(b,ai){
  const opponent=ai==="X"?"O":"X";
  let best=-Infinity, move;
  for(let i=0;i<9;i++)if(!b[i]){
    b[i]=ai;const score=minimax(b,false,ai,opponent);b[i]=null;
    if(score>best){best=score;move=i;}
  }
  return move;
}
function minimax(b,maximizing,ai,opponent){
  const w=checkWinner(b);
  if(w)return w.winner===ai?10:-10;
  if(b.every(Boolean))return 0;
  if(maximizing){
    let best=-Infinity;
    for(let i=0;i<9;i++)if(!b[i]){b[i]=ai;best=Math.max(best,minimax(b,false,ai,opponent));b[i]=null;}
    return best;
  } else {
    let best=Infinity;
    for(let i=0;i<9;i++)if(!b[i]){b[i]=opponent;best=Math.min(best,minimax(b,true,ai,opponent));b[i]=null;}
    return best;
  }
}

updateHomeStats();
