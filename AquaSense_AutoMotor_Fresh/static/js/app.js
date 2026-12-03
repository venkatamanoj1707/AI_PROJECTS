let lastMotor = null;
let lastLevel = null;

async function getStatus(){
    const response = await fetch("/api/status");
    const data = await response.json();
    updateUI(data);
}

function updateUI(data){
    const level = data.water_level;
    const limitInput = document.getElementById("fullLimitInput");
    if(document.activeElement !== limitInput){
        limitInput.value = data.full_limit;
        document.getElementById("fullLimitValue").textContent = data.full_limit + "%";
    }
    document.getElementById("logicFullLimit").textContent = "Water = " + data.full_limit + "%";
    document.getElementById("fullLimitStep").textContent = "At " + data.full_limit + "%, motor automatically stops.";

    document.getElementById("level").textContent = level.toFixed(1) + "%";
    document.getElementById("litres").textContent = data.litres.toFixed(0) + " L";
    document.getElementById("tankPercent").textContent = level.toFixed(1) + "%";

    const motor = document.getElementById("motor");
    const motorDisplay = document.getElementById("motorDisplay");
    const motorLabel = document.getElementById("motorLabel");
    const motorText = document.getElementById("motorText");

    if(data.motor_on){
        motor.textContent = "ON";
        motor.classList.add("on");
        motorDisplay.classList.add("on");
        motorLabel.textContent = "⚡ MOTOR RUNNING";
        motorText.textContent = "Water is filling automatically";
    }else{
        motor.textContent = "OFF";
        motor.classList.remove("on");
        motorDisplay.classList.remove("on");

        if(level >= data.full_limit){
            motorLabel.textContent = "✓ MOTOR STOPPED";
            motorText.textContent = "Fill limit reached";
        }else if(level <= data.low_limit){
            motorLabel.textContent = "WAITING";
            motorText.textContent = "Low-level trigger detected";
        }else{
            motorLabel.textContent = "MOTOR OFF";
            motorText.textContent = "Waiting for low level";
        }
    }

    const water = document.getElementById("water");
    water.style.height = Math.max(2, level) + "%";

    const badge = document.getElementById("tankBadge");
    const message = document.getElementById("tankMessage");

    if(level >= data.full_limit){
        badge.textContent = "LIMIT";
        badge.className = "badge full";
        message.textContent = "🛑 Fill limit reached — motor stopped.";
    }else if(data.motor_on){
        badge.textContent = "FILLING";
        badge.className = "badge normal";
        message.textContent = "⚡ Motor ON — water is filling the tank.";
    }else if(level <= data.low_limit){
        badge.textContent = "LOW";
        badge.className = "badge";
        badge.style.color = "#ffd166";
        message.textContent = "⚠️ Low water — automatic motor start.";
    }else{
        badge.textContent = "NORMAL";
        badge.className = "badge normal";
        message.textContent = "✓ Water level is normal.";
    }

    if(lastMotor === false && data.motor_on === true){
        notify("⚡ Water is low — MOTOR AUTOMATICALLY ON");
    }

    if(lastMotor === true && data.motor_on === false && level >= data.full_limit){
        notify("🛑 Fill limit reached — motor automatically off");
    }

    lastMotor = data.motor_on;
    lastLevel = level;
}

function previewLimit(value){
    document.getElementById("fullLimitValue").textContent = value + "%";
}

async function saveLimit(){
    const fullLimit = Number(document.getElementById("fullLimitInput").value);
    const response = await fetch("/api/limit",{
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({full_limit:fullLimit})
    });
    const data = await response.json();
    if(!response.ok){
        notify(data.error || "Unable to save fill limit");
        return;
    }
    updateUI(data);
    notify("Tank fill limit set to " + data.full_limit + "%");
}

async function resetTank(){
    const response = await fetch("/api/reset",{method:"POST"});
    updateUI(await response.json());
    notify("Demo reset to 25%");
}

async function toggleManual(){
    const response = await fetch("/api/motor",{method:"POST"});
    updateUI(await response.json());
    notify("Manual motor control enabled");
}

async function enableAuto(){
    const response = await fetch("/api/auto",{method:"POST"});
    updateUI(await response.json());
    notify("Automatic control enabled");
}

function notify(message){
    const box=document.getElementById("notification");
    box.textContent=message;
    box.classList.add("show");

    clearTimeout(window.notifyTimer);
    window.notifyTimer=setTimeout(()=>{
        box.classList.remove("show");
    },3000);
}

getStatus();
setInterval(getStatus,250);
