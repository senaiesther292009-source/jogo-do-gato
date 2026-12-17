import streamlit as st
import streamlit.components.v1 as components

# Configuração da página Streamlit
st.set_page_config(
    page_title="Super Meow World - SNES Style",
    page_icon="🐱",
    layout="centered",
)

# Estilo CSS customizado para deixar a interface do Streamlit limpa e com cara de console retrô
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
            max-width: 900px;
        }
        h1 {
            text-align: center;
            font-family: 'Courier New', Courier, monospace;
            color: #FFCA28;
            text-shadow: 3px 3px 0px #000;
            margin-bottom: 0.2rem;
        }
        .subtitle {
            text-align: center;
            font-family: monospace;
            color: #ddd;
            margin-bottom: 1rem;
        }
    </style>
    <h1>🐱 SUPER MEOW WORLD 🐟</h1>
    <div class="subtitle">Use as <b>Setas Direcionais</b> para andar e <b>ESPAÇO</b> para pular! (Clique no jogo para focar)</div>
    """,
    unsafe_allow_html=True,
)

# Código HTML5 + CSS + JavaScript contendo a engine completa do jogo
game_html = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<style>
    body {
        margin: 0;
        padding: 0;
        background-color: #111;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        font-family: 'Courier New', Courier, monospace;
        overflow: hidden;
        user-select: none;
    }
    #game-container {
        position: relative;
        border: 4px solid #333;
        border-radius: 8px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.8);
        background: #5c94fc; /* Azul clássico SNES */
    }
    canvas {
        display: block;
        image-rendering: pixelated;
    }
    #ui-hint {
        color: #aaa;
        font-size: 13px;
        margin-top: 8px;
    }
</style>
</head>
<body>

<div id="game-container">
    <canvas id="gameCanvas" width="800" height="450"></canvas>
</div>
<div id="ui-hint">Clique na tela do jogo caso as teclas não respondam | Reiniciar fase: Tecla R</div>

<script>
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

// ================= CONFIGURAÇÕES GLOBAIS =================
const GRAVITY = 0.6;
const FRICTION = 0.82;
const LEVEL_WIDTH = 3200; // Comprimento total da fase
const GROUND_Y = 380;

// Estado do Jogo
let gameState = 'playing'; // 'playing', 'stage_clear', 'game_over'
let level = 1;
let fishCount = 0;
let lives = 3;
let cameraX = 0;
let stageClearTimer = 0;

// Controles
const keys = {
    ArrowLeft: false,
    ArrowRight: false,
    Space: false
};

window.addEventListener('keydown', (e) => {
    if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", " "].includes(e.key) || e.code === "Space") {
        e.preventDefault();
    }
    if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.ArrowLeft = true;
    if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.ArrowRight = true;
    if (e.code === "Space" || e.key === "ArrowUp" || e.key === "w" || e.key === "W") {
        keys.Space = true;
    }
    if ((e.key === "r" || e.key === "R") && gameState === 'game_over') {
        resetGame();
    }
});

window.addEventListener('keyup', (e) => {
    if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") keys.ArrowLeft = false;
    if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") keys.ArrowRight = false;
    if (e.code === "Space" || e.key === "ArrowUp" || e.key === "w" || e.key === "W") {
        keys.Space = false;
    }
});

// ================= ENTIDADES =================
const player = {
    x: 60,
    y: GROUND_Y - 44,
    w: 36,
    h: 44,
    vx: 0,
    vy: 0,
    speed: 0.9,
    maxSpeed: 5.5,
    jumpPower: -13.5,
    onGround: false,
    facingRight: true,
    invincibleTimer: 0,
    animFrame: 0
};

let platforms = [];
let enemies = [];
let fishes = [];
let lifeItems = [];
let particles = [];
let goalX = LEVEL_WIDTH - 220;

// Geração procedural das fases (Início limpo na grama, plataformas surgem conforme avança)
function initLevel(lvl) {
    player.x = 60;
    player.y = GROUND_Y - player.h;
    player.vx = 0;
    player.vy = 0;
    player.invincibleTimer = 0;
    cameraX = 0;
    gameState = 'playing';

    platforms = [];
    enemies = [];
    fishes = [];
    lifeItems = [];
    particles = [];

    // 1. Os primeiros 650px são APENAS grama (sem plataformas flutuantes) como especificado.
    // A partir de x = 680, começam as plataformas progressivas.
    const platPatterns = [
        { x: 680, y: 300, w: 140 },
        { x: 920, y: 240, w: 120 },
        { x: 1180, y: 310, w: 160 },
        { x: 1450, y: 220, w: 130 },
        { x: 1700, y: 290, w: 150 },
        { x: 1960, y: 200, w: 120 },
        { x: 2200, y: 270, w: 180 },
        { x: 2500, y: 210, w: 140 },
        { x: 2740, y: 290, w: 130 },
    ];

    // Ajusta altura levemente conforme o nível para variar as fases
    platPatterns.forEach((p, idx) => {
        const yOffset = ((lvl - 1) * 15 * (idx % 2 === 0 ? 1 : -1));
        const finalY = Math.max(170, Math.min(320, p.y + yOffset));
        platforms.push({ x: p.x, y: finalY, w: p.w, h: 24 });

        // Peixes sobre as plataformas
        fishes.push({ x: p.x + p.w / 2 - 12, y: finalY - 35, w: 24, h: 16, collected: false, bobOffset: idx });
        if (p.w >= 140) {
            fishes.push({ x: p.x + 25, y: finalY - 35, w: 24, h: 16, collected: false, bobOffset: idx + 1 });
            fishes.push({ x: p.x + p.w - 49, y: finalY - 35, w: 24, h: 16, collected: false, bobOffset: idx + 2 });
        }
    });

    // Alguns peixes pelo caminho na grama também
    for (let x = 350; x < LEVEL_WIDTH - 400; x += 380) {
        fishes.push({ x: x, y: GROUND_Y - 36, w: 24, h: 16, collected: false, bobOffset: x * 0.01 });
    }

    // Cabeças de gato (Vidas Extras) em pontos altos/recompensadores
    lifeItems.push({ x: 1495, y: 160, w: 28, h: 26, collected: false });
    lifeItems.push({ x: 2555, y: 150, w: 28, h: 26, collected: false });

    // Inimigos (Insetos Mutantes) - Aumenta velocidade e quantidade por fase
    const enemyBaseSpeed = 1.4 + (lvl - 1) * 0.45;
    const enemySpawns = [520, 820, 1100, 1380, 1650, 1900, 2180, 2440, 2680, 2860];
    
    enemySpawns.forEach((ex, i) => {
        if (i % 2 === 0 || lvl >= 2 || i < 7) {
            enemies.push({
                x: ex,
                y: GROUND_Y - 32,
                w: 38,
                h: 32,
                vx: (i % 2 === 0 ? -1 : 1) * enemyBaseSpeed,
                minX: ex - 130,
                maxX: ex + 130,
                alive: true,
                anim: i * 0.5
            });
        }
    });
}

function resetGame() {
    level = 1;
    fishCount = 0;
    lives = 3;
    initLevel(level);
}

// ================= PARTÍCULAS =================
function spawnParticles(x, y, color, count = 10) {
    for (let i = 0; i < count; i++) {
        particles.push({
            x: x,
            y: y,
            vx: (Math.random() - 0.5) * 7,
            vy: (Math.random() - 1) * 6,
            life: 25 + Math.random() * 15,
            color: color,
            size: 3 + Math.random() * 4
        });
    }
}

// ================= FÍSICA E ATUALIZAÇÃO =================
function update() {
    if (gameState === 'stage_clear') {
        stageClearTimer--;
        if (stageClearTimer <= 0) {
            level++;
            initLevel(level);
        }
        return;
    }
    if (gameState === 'game_over') return;

    // Movimento horizontal do Gato
    if (keys.ArrowLeft) {
        player.vx -= player.speed;
        player.facingRight = false;
        player.animFrame += 0.25;
    }
    if (keys.ArrowRight) {
        player.vx += player.speed;
        player.facingRight = true;
        player.animFrame += 0.25;
    }

    // Limitar velocidade e aplicar atrito
    if (player.vx > player.maxSpeed) player.vx = player.maxSpeed;
    if (player.vx < -player.maxSpeed) player.vx = -player.maxSpeed;
    if (!keys.ArrowLeft && !keys.ArrowRight) {
        player.vx *= FRICTION;
        if (Math.abs(player.vx) < 0.1) player.vx = 0;
        player.animFrame = 0;
    }

    // Pulo
    if (keys.Space && player.onGround) {
        player.vy = player.jumpPower;
        player.onGround = false;
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#fff', 5);
    }

    // Gravidade
    player.vy += GRAVITY;
    player.x += player.vx;
    player.y += player.vy;

    // Limites da fase
    if (player.x < 10) { player.x = 10; player.vx = 0; }
    if (player.x > LEVEL_WIDTH - player.w) { player.x = LEVEL_WIDTH - player.w; }

    // Colisão com o chão (Grama)
    player.onGround = false;
    if (player.y + player.h >= GROUND_Y) {
        player.y = GROUND_Y - player.h;
        player.vy = 0;
        player.onGround = true;
    }

    // Colisão com plataformas (estilo one-way / sólida por cima como Mario World)
    platforms.forEach(p => {
        if (
            player.vy >= 0 &&
            player.x + player.w - 6 > p.x &&
            player.x + 6 < p.x + p.w &&
            player.y + player.h >= p.y &&
            player.y + player.h - player.vy <= p.y + 10
        ) {
            player.y = p.y - player.h;
            player.vy = 0;
            player.onGround = true;
        }
    });

    // Invencibilidade temporária pós-dano
    if (player.invincibleTimer > 0) player.invincibleTimer--;

    // Atualizar inimigos (Insetos Mutantes) e checar colisões
    enemies.forEach(e => {
        if (!e.alive) return;
        e.x += e.vx;
        e.anim += 0.2;

        if (e.x < e.minX || e.x > e.maxX || e.x < 300) {
            e.vx *= -1;
        }

        // Checar colisão com o gato
        if (rectOverlap(player, e)) {
            // Verifica se o gato está caindo em cima da cabeça do inseto mutante
            const isStomping = (player.vy > 0) && (player.y + player.h - player.vy <= e.y + e.h * 0.65);

            if (isStomping) {
                // Mata o inseto mutante!
                e.alive = false;
                player.vy = -10; // Quique após pisar
                spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#76ff03', 14);
                spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#aa00ff', 8);
            } else if (player.invincibleTimer <= 0) {
                // Dano ao jogador
                lives--;
                player.invincibleTimer = 90; // 1.5s de invencibilidade
                player.vy = -8;
                player.vx = player.x < e.x ? -6 : 6;
                spawnParticles(player.x + player.w / 2, player.y + player.h / 2, '#ff1744', 12);

                if (lives <= 0) {
                    gameState = 'game_over';
                }
            }
        }
    });

    // Coletar Peixes
    fishes.forEach(f => {
        if (!f.collected && rectOverlap(player, f)) {
            f.collected = true;
            fishCount++;
            spawnParticles(f.x + f.w / 2, f.y + f.h / 2, '#40c4ff', 8);
        }
    });

    // Coletar Vidas Extras (Cabeça de Gato)
    lifeItems.forEach(item => {
        if (!item.collected && rectOverlap(player, item)) {
            item.collected = true;
            lives++;
            spawnParticles(item.x + item.w / 2, item.y + item.h / 2, '#ffea00', 15);
        }
    });

    // Verificar chegada ao final da fase
    if (player.x >= goalX) {
        gameState = 'stage_clear';
        stageClearTimer = 180; // ~3 segundos mostrando o gato sorrindo com joinha
        spawnParticles(player.x, player.y, '#ffea00', 25);
        spawnParticles(player.x, player.y, '#00e676', 25);
    }

    // Atualizar Câmera
    cameraX = player.x - canvas.width * 0.35;
    if (cameraX < 0) cameraX = 0;
    if (cameraX > LEVEL_WIDTH - canvas.width) cameraX = LEVEL_WIDTH - canvas.width;

    // Atualizar Partículas
    for (let i = particles.length - 1; i >= 0; i--) {
        const pt = particles[i];
        pt.x += pt.vx;
        pt.y += pt.vy;
        pt.vy += 0.2;
        pt.life--;
        if (pt.life <= 0) particles.splice(i, 1);
    }
}

function rectOverlap(a, b) {
    return a.x < b.x + b.w &&
           a.x + a.w > b.x &&
           a.y < b.y + b.h &&
           a.y + a.h > b.y;
}

// ================= DESENHO (PIXEL ART STYLE SNES) =================
function drawBackground() {
    // Céu em gradiente suave SNES
    const sky = ctx.createLinearGradient(0, 0, 0, GROUND_Y);
    sky.addColorStop(0, '#448aff');
    sky.addColorStop(1, '#90caf9');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Nuvens em parallax
    ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
    for (let i = 0; i < 8; i++) {
        const cx = ((i * 260) - cameraX * 0.25) % (canvas.width + 200);
        const drawX = cx < -100 ? cx + canvas.width + 200 : cx;
        const cy = 60 + (i % 3) * 45;
        ctx.beginPath();
        ctx.arc(drawX, cy, 24, 0, Math.PI * 2);
        ctx.arc(drawX + 22, cy - 10, 28, 0, Math.PI * 2);
        ctx.arc(drawX + 48, cy, 22, 0, Math.PI * 2);
        ctx.fill();
    }

    // Colinas verdes estilo Super Mario World (Parallax)
    ctx.fillStyle = '#4caf50';
    for (let i = 0; i < 6; i++) {
        const hx = (i * 380) - (cameraX * 0.4) % 380 - 100;
        ctx.beginPath();
        ctx.arc(hx, GROUND_Y, 130, Math.PI, 0);
        ctx.fill();
        ctx.strokeStyle = '#2e7d32';
        ctx.lineWidth = 4;
        ctx.stroke();
    }
}

function drawGroundAndPlatforms() {
    // Chão de grama contínua
    const startX = Math.floor(cameraX / 40) * 40;
    for (let x = startX; x < cameraX + canvas.width + 40; x += 40) {
        const sx = x - cameraX;
        // Terra
        ctx.fillStyle = '#8d6e63';
        ctx.fillRect(sx, GROUND_Y + 12, 40, canvas.height - GROUND_Y);
        ctx.fillStyle = '#6d4c41';
        ctx.fillRect(sx + 6, GROUND_Y + 24, 12, 10);
        ctx.fillRect(sx + 24, GROUND_Y + 40, 10, 8);
        // Topo de Grama
        ctx.fillStyle = '#43a047';
        ctx.fillRect(sx, GROUND_Y, 40, 14);
        ctx.fillStyle = '#76ff03';
        ctx.fillRect(sx, GROUND_Y, 40, 4);
    }

    // Plataformas flutuantes (aparecem após o início livre)
    platforms.forEach(p => {
        if (p.x + p.w < cameraX || p.x > cameraX + canvas.width) return;
        const sx = p.x - cameraX;
        // Base de madeira/pedra SNES
        ctx.fillStyle = '#a1887f';
        ctx.fillRect(sx, p.y, p.w, p.h);
        ctx.strokeStyle = '#3e2723';
        ctx.lineWidth = 3;
        ctx.strokeRect(sx, p.y, p.w, p.h);
        // Grama em cima da plataforma
        ctx.fillStyle = '#4caf50';
        ctx.fillRect(sx, p.y, p.w, 8);
        ctx.fillStyle = '#b9f6ca';
        ctx.fillRect(sx + 2, p.y + 1, p.w - 4, 2);
    });

    // Bandeira / Portal de Fim de Fase
    const gx = goalX - cameraX;
    if (gx > -100 && gx < canvas.width + 100) {
        // Mastro
        ctx.fillStyle = '#ffd54f';
        ctx.fillRect(gx + 15, GROUND_Y - 190, 10, 190);
        ctx.beginPath();
        ctx.arc(gx + 20, GROUND_Y - 194, 10, 0, Math.PI * 2);
        ctx.fill();
        // Placa/Bandeira
        ctx.fillStyle = '#e53935';
        ctx.fillRect(gx + 25, GROUND_Y - 180, 68, 42);
        ctx.fillStyle = '#fff';
        ctx.font = 'bold 14px monospace';
        ctx.fillText('FIM', gx + 42, GROUND_Y - 154);
    }
}

function drawCatPlayer() {
    if (player.invincibleTimer > 0 && Math.floor(player.invincibleTimer / 5) % 2 === 0) return;

    const sx = player.x - cameraX;
    const sy = player.y;

    ctx.save();
    ctx.translate(sx + player.w / 2, sy + player.h / 2);
    if (!player.facingRight) ctx.scale(-1, 1);

    // Cauda animada
    const tailWag = Math.sin(Date.now() * 0.015) * 4;
    ctx.strokeStyle = '#ff9800';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(-12, 6);
    ctx.quadraticCurveTo(-24, tailWag, -20, -10 + tailWag);
    ctx.stroke();

    // Pernas (animação simples de corrida)
    const legSwing = Math.sin(player.animFrame * 2) * 5;
    ctx.fillStyle = '#e65100';
    ctx.fillRect(-9 + legSwing, 12, 8, 10);
    ctx.fillRect(2 - legSwing, 12, 8, 10);

    // Corpo do Gato
    ctx.fillStyle = '#ff9800';
    ctx.fillRect(-13, -4, 26, 20);
    // Barriguinha branca
    ctx.fillStyle = '#fff3e0';
    ctx.fillRect(-6, -2, 12, 14);

    // Cabeça do Gato
    ctx.fillStyle = '#ff9800';
    ctx.beginPath();
    ctx.roundRect(-15, -24, 30, 24, 8);
    ctx.fill();

    // Orelhas
    ctx.beginPath();
    ctx.moveTo(-13, -22); ctx.lineTo(-10, -34); ctx.lineTo(-2, -23);
    ctx.moveTo(13, -22); ctx.lineTo(10, -34); ctx.lineTo(2, -23);
    ctx.fill();
    // Interior das orelhas
    ctx.fillStyle = '#f48fb1';
    ctx.beginPath();
    ctx.moveTo(-10, -23); ctx.lineTo(-9, -30); ctx.lineTo(-4, -23);
    ctx.moveTo(10, -23); ctx.lineTo(9, -30); ctx.lineTo(4, -23);
    ctx.fill();

    // Olhos
    ctx.fillStyle = '#000';
    ctx.fillRect(2, -16, 4, 6);
    ctx.fillStyle = '#fff';
    ctx.fillRect(3, -15, 2, 2);

    // Focinho & Bigodes
    ctx.fillStyle = '#f06292';
    ctx.fillRect(10, -10, 4, 3);
    ctx.strokeStyle = '#333';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(10, -8); ctx.lineTo(19, -10);
    ctx.moveTo(10, -6); ctx.lineTo(19, -4);
    ctx.stroke();

    ctx.restore();
}

function drawMutantInsect(e) {
    if (!e.alive) return;
    if (e.x + e.w < cameraX || e.x > cameraX + canvas.width) return;

    const sx = e.x - cameraX;
    const sy = e.y;
    const legMove = Math.sin(e.anim * 2) * 3;

    // Patas mutantes
    ctx.strokeStyle = '#4a148c';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(sx + 6, sy + 20); ctx.lineTo(sx + 2 + legMove, sy + 32);
    ctx.moveTo(sx + 16, sy + 20); ctx.lineTo(sx + 16 - legMove, sy + 32);
    ctx.moveTo(sx + 26, sy + 20); ctx.lineTo(sx + 26 + legMove, sy + 32);
    ctx.moveTo(sx + 34, sy + 20); ctx.lineTo(sx + 38 - legMove, sy + 32);
    ctx.stroke();

    // Corpo / Carapaça Mutante (Roxo com brilho tóxico verde)
    ctx.fillStyle = '#7b1fa2';
    ctx.beginPath();
    ctx.ellipse(sx + e.w / 2, sy + 16, 19, 13, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#76ff03';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Espinhos / Antenas radioativas
    ctx.strokeStyle = '#76ff03';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(sx + 10, sy + 5); ctx.lineTo(sx + 4, sy - 6);
    ctx.moveTo(sx + 28, sy + 5); ctx.lineTo(sx + 34, sy - 6);
    ctx.stroke();

    // Olhos vermelhos brilhantes
    ctx.fillStyle = '#ff1744';
    ctx.beginPath();
    ctx.arc(sx + 12, sy + 15, 4, 0, Math.PI * 2);
    ctx.arc(sx + 26, sy + 15, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffea00';
    ctx.fillRect(sx + 11, sy + 14, 2, 2);
    ctx.fillRect(sx + 25, sy + 14, 2, 2);
}

function drawFish(f) {
    if (f.collected) return;
    if (f.x + f.w < cameraX || f.x > cameraX + canvas.width) return;

    const sx = f.x - cameraX;
    const sy = f.y + Math.sin(Date.now() * 0.006 + f.bobOffset) * 4;

    // Cauda do peixe
    ctx.fillStyle = '#0288d1';
    ctx.beginPath();
    ctx.moveTo(sx + 18, sy + 8);
    ctx.lineTo(sx + 26, sy + 1);
    ctx.lineTo(sx + 26, sy + 15);
    ctx.closePath();
    ctx.fill();

    // Corpo do peixe
    ctx.fillStyle = '#40c4ff';
    ctx.beginPath();
    ctx.ellipse(sx + 11, sy + 8, 11, 7, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#01579b';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Olho
    ctx.fillStyle = '#fff';
    ctx.beginPath(); ctx.arc(sx + 6, sy + 6, 2.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#000';
    ctx.beginPath(); ctx.arc(sx + 5.5, sy + 6, 1.2, 0, Math.PI * 2); ctx.fill();
}

function drawCatHeadIcon(x, y, scale = 1) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);

    // Cabeça
    ctx.fillStyle = '#ff9800';
    ctx.beginPath();
    ctx.arc(0, 0, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#e65100';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Orelhas
    ctx.fillStyle = '#ff9800';
    ctx.beginPath();
    ctx.moveTo(-10, -6); ctx.lineTo(-11, -17); ctx.lineTo(-2, -11);
    ctx.moveTo(10, -6); ctx.lineTo(11, -17); ctx.lineTo(2, -11);
    ctx.fill();

    // Olhos
    ctx.fillStyle = '#000';
    ctx.beginPath();
    ctx.arc(-4, -2, 1.8, 0, Math.PI * 2);
    ctx.arc(4, -2, 1.8, 0, Math.PI * 2);
    ctx.fill();

    // Nariz
    ctx.fillStyle = '#f06292';
    ctx.fillRect(-2, 2, 4, 2.5);

    ctx.restore();
}

function drawHUD() {
    // Barra superior semi-transparente estilo SNES
    ctx.fillStyle = 'rgba(0, 0, 0, 0.55)';
    ctx.fillRect(0, 0, canvas.width, 46);

    // Placar de Vidas (Cabeças de Gato)
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 18px monospace';
    ctx.fillText('VIDAS:', 16, 29);
    drawCatHeadIcon(100, 24, 0.95);
    ctx.fillStyle = '#ffea00';
    ctx.fillText(`x ${lives}`, 120, 29);

    // Placar de Peixes
    ctx.fillStyle = '#40c4ff';
    ctx.beginPath();
    ctx.ellipse(230, 23, 10, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#0288d1';
    ctx.beginPath();
    ctx.moveTo(238, 23); ctx.lineTo(246, 17); ctx.lineTo(246, 29); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.fillText(`PEIXES: ${fishCount}`, 256, 29);

    // Fase Atual
    ctx.fillStyle = '#fff';
    ctx.fillText(`FASE ${level}`, canvas.width - 105, 29);
}

// Tela de Vitória da Fase: Gato sorrindo fazendo joinha 👍
function drawStageClearScreen() {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.72)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    const cx = canvas.width / 2;
    const cy = canvas.height / 2 + 10;

    // Título
    ctx.fillStyle = '#ffea00';
    ctx.font = 'bold 38px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(`FASE ${level} CONCLUÍDA!`, cx, 85);

    // Desenho grande do Gato sorrindo e fazendo joinha 👍
    ctx.save();
    ctx.translate(cx, cy);

    // Corpo
    ctx.fillStyle = '#ff9800';
    ctx.beginPath();
    ctx.roundRect(-45, 20, 90, 75, 20);
    ctx.fill();
    ctx.fillStyle = '#fff3e0';
    ctx.beginPath();
    ctx.ellipse(0, 58, 26, 30, 0, 0, Math.PI * 2);
    ctx.fill();

    // Cabeça
    ctx.fillStyle = '#ff9800';
    ctx.beginPath();
    ctx.arc(0, -10, 55, 0, Math.PI * 2);
    ctx.fill();

    // Orelhas
    ctx.beginPath();
    ctx.moveTo(-48, -32); ctx.lineTo(-42, -85); ctx.lineTo(-10, -56);
    ctx.moveTo(48, -32); ctx.lineTo(42, -85); ctx.lineTo(10, -56);
    ctx.fill();
    ctx.fillStyle = '#f48fb1';
    ctx.beginPath();
    ctx.moveTo(-40, -38); ctx.lineTo(-37, -72); ctx.lineTo(-16, -53);
    ctx.moveTo(40, -38); ctx.lineTo(37, -72); ctx.lineTo(16, -53);
    ctx.fill();

    // Olhos felizes (sorrindo ^ ^)
    ctx.strokeStyle = '#000';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(-20, -16, 10, Math.PI, 0);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(20, -16, 10, Math.PI, 0);
    ctx.stroke();

    // Sorriso largo
    ctx.beginPath();
    ctx.arc(0, 4, 22, 0.1 * Math.PI, 0.9 * Math.PI);
    ctx.stroke();

    // Mãozinha fazendo Joinha (Thumbs Up!)
    ctx.save();
    ctx.translate(78, 28);
    // Braço
    ctx.fillStyle = '#ff9800';
    ctx.fillRect(-38, -8, 42, 22);
    // Punho/Mão
    ctx.fillStyle = '#ffb74d';
    ctx.beginPath();
    ctx.roundRect(0, -14, 34, 36, 10);
    ctx.fill();
    // Polegar para cima 👍
    ctx.beginPath();
    ctx.roundRect(4, -40, 14, 30, 7);
    ctx.fill();
    ctx.strokeStyle = '#e65100';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();

    ctx.restore();

    ctx.fillStyle = '#fff';
    ctx.font = 'bold 20px monospace';
    ctx.fillText(`Indo para a Fase ${level + 1}...`, cx, canvas.height - 45);
    ctx.textAlign = 'left';
}

function drawGameOverScreen() {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.78)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.textAlign = 'center';
    ctx.fillStyle = '#ff1744';
    ctx.font = 'bold 48px monospace';
    ctx.fillText('GAME OVER', canvas.width / 2, canvas.height / 2 - 20);

    ctx.fillStyle = '#fff';
    ctx.font = 'bold 20px monospace';
    ctx.fillText(`Peixes coletados: ${fishCount}`, canvas.width / 2, canvas.height / 2 + 25);
    ctx.fillStyle = '#ffea00';
    ctx.fillText('Pressione "R" para jogar novamente', canvas.width / 2, canvas.height / 2 + 65);
    ctx.textAlign = 'left';
}

function render() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    drawBackground();
    drawGroundAndPlatforms();

    fishes.forEach(drawFish);
    lifeItems.forEach(item => {
        if (!item.collected) {
            const sx = item.x - cameraX;
            const sy = item.y + Math.sin(Date.now() * 0.007) * 4;
            drawCatHeadIcon(sx + 14, sy + 14, 1.15);
        }
    });

    enemies.forEach(drawMutantInsect);
    drawCatPlayer();

    // Partículas
    particles.forEach(pt => {
        ctx.fillStyle = pt.color;
        ctx.fillRect(pt.x - cameraX, pt.y, pt.size, pt.size);
    });

    drawHUD();

    if (gameState === 'stage_clear') {
        drawStageClearScreen();
    } else if (gameState === 'game_over') {
        drawGameOverScreen();
    }
}

function gameLoop() {
    update();
    render();
    requestAnimationFrame(gameLoop);
}

// Iniciar o jogo na Fase 1
initLevel(level);
gameLoop();
</script>
</body>
</html>
"""

# Renderiza o jogo dentro do Streamlit
components.html(game_html, height=520, scrolling=False)

