-- Proyecto Zelo - Maquina de Estados y Ciclo Dia/Noche en Lua 5.4
-- Controla animaciones procedurales del personaje y la iluminacion segun la hora local.

local Zelo = {
    state = "IDLE",
    time_acc = 0.0,
    hour = 12,
    minute = 0,
    speech_energy = 0.0,
    -- Pose actual suavizada (rotaciones en grados, traslacion en metros)
    pose = {
        head_rx = -14.0, head_ry = 0.0, head_rz = 0.0,
        torso_rx = 0.0,  torso_tz = 0.0,
        arm_r_rx = 0.0,  arm_r_rz = 0.0,
        arm_l_rx = 0.0
    }
}

local function clamp(x, lo, hi)
    if x < lo then return lo end
    if x > hi then return hi end
    return x
end

local function lerp(a, b, t)
    return a + (b - a) * clamp(t, 0.0, 1.0)
end

local function lerp_rgb(c1, c2, t)
    return { lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t), lerp(c1[3], c2[3], t) }
end

-- Paletas de iluminacion (Dia, Atardecer, Noche)
local PALETTE_DAY = {
    bg      = { 0.78, 0.87, 0.96 },
    ambient = { 0.48, 0.52, 0.58 },
    sun     = { 0.98, 0.95, 0.88 },
    lamp    = 0.0
}

local PALETTE_DUSK = {
    bg      = { 0.36, 0.25, 0.38 },
    ambient = { 0.30, 0.22, 0.30 },
    sun     = { 0.95, 0.55, 0.32 },
    lamp    = 0.65
}

local PALETTE_NIGHT = {
    bg      = { 0.14, 0.12, 0.22 },
    ambient = { 0.34, 0.31, 0.42 },
    sun     = { 0.92, 0.66, 0.46 },
    lamp    = 1.0
}

local function compute_lighting(hour, minute)
    local h = hour + (minute / 60.0)
    local bg, amb, sun, lamp

    if h >= 6.0 and h < 17.5 then
        -- Dia pleno
        bg, amb, sun, lamp = PALETTE_DAY.bg, PALETTE_DAY.ambient, PALETTE_DAY.sun, PALETTE_DAY.lamp
    elseif h >= 17.5 and h < 19.0 then
        -- Dia -> Atardecer
        local t = (h - 17.5) / 1.5
        bg   = lerp_rgb(PALETTE_DAY.bg, PALETTE_DUSK.bg, t)
        amb  = lerp_rgb(PALETTE_DAY.ambient, PALETTE_DUSK.ambient, t)
        sun  = lerp_rgb(PALETTE_DAY.sun, PALETTE_DUSK.sun, t)
        lamp = lerp(PALETTE_DAY.lamp, PALETTE_DUSK.lamp, t)
    elseif h >= 19.0 and h < 20.0 then
        -- Atardecer -> Noche
        local t = (h - 19.0) / 1.0
        bg   = lerp_rgb(PALETTE_DUSK.bg, PALETTE_NIGHT.bg, t)
        amb  = lerp_rgb(PALETTE_DUSK.ambient, PALETTE_NIGHT.ambient, t)
        sun  = lerp_rgb(PALETTE_DUSK.sun, PALETTE_NIGHT.sun, t)
        lamp = lerp(PALETTE_DUSK.lamp, PALETTE_NIGHT.lamp, t)
    elseif h >= 5.0 and h < 6.0 then
        -- Amanecer: Noche -> Dia
        local t = (h - 5.0) / 1.0
        bg   = lerp_rgb(PALETTE_NIGHT.bg, PALETTE_DAY.bg, t)
        amb  = lerp_rgb(PALETTE_NIGHT.ambient, PALETTE_DAY.ambient, t)
        sun  = lerp_rgb(PALETTE_NIGHT.sun, PALETTE_DAY.sun, t)
        lamp = lerp(PALETTE_NIGHT.lamp, PALETTE_DAY.lamp, t)
    else
        -- Noche (20:00 - 05:00)
        bg, amb, sun, lamp = PALETTE_NIGHT.bg, PALETTE_NIGHT.ambient, PALETTE_NIGHT.sun, PALETTE_NIGHT.lamp
    end

    -- Enviar a C++ (si la funcion nativa esta registrada)
    if set_lighting then
        set_lighting(
            amb[1], amb[2], amb[3],
            sun[1], sun[2], sun[3],
            lamp,
            bg[1], bg[2], bg[3]
        )
    end
end

function on_time_update(hour, minute)
    Zelo.hour = hour
    Zelo.minute = minute
    compute_lighting(hour, minute)
end

function on_state_change(new_state)
    Zelo.state = new_state or "IDLE"
end

function on_speech_energy(energy)
    Zelo.speech_energy = clamp(energy or 0.0, 0.0, 1.0)
end

function get_target_fps()
    if Zelo.state == "IDLE" then
        return 30
    end
    return 60
end

function on_update(dt)
    if dt > 0.1 then dt = 0.1 end
    Zelo.time_acc = Zelo.time_acc + dt
    local t = Zelo.time_acc
    local smooth = clamp(dt * 8.0, 0.0, 1.0)

    -- Objetivos de pose por estado
    local tgt_head_rx = -14.0
    local tgt_head_ry = 0.0
    local tgt_head_rz = 0.0
    local tgt_torso_rx = 0.0
    local tgt_torso_tz = math.sin(t * 1.8) * 0.004
    local tgt_arm_r_rx = 0.0
    local tgt_arm_r_rz = 0.0
    local tgt_arm_l_rx = 0.0

    if Zelo.state == "IDLE" then
        -- Estudiando: mira hacia el libro y escribe suavemente con la mano derecha
        tgt_head_rx = -15.0 + math.sin(t * 0.9) * 1.8
        tgt_head_rz = math.sin(t * 0.45) * 4.0
        tgt_arm_r_rx = math.sin(t * 4.5) * 2.5
        tgt_arm_r_rz = math.cos(t * 3.2) * 3.0
    elseif Zelo.state == "LISTENING" then
        -- Levanta la mirada hacia el usuario atento
        tgt_head_rx = 6.0 + math.sin(t * 2.0) * 1.5
        tgt_head_ry = 3.0
        tgt_head_rz = 0.0
        tgt_torso_rx = -3.0
    elseif Zelo.state == "THINKING" then
        -- Inclinacion pensativa mientras LiteRT-LM genera los primeros tokens
        tgt_head_rx = 4.0
        tgt_head_ry = 9.0 * math.sin(t * 1.4)
        tgt_head_rz = 8.0
        tgt_arm_l_rx = 4.0
    elseif Zelo.state == "SPEAKING" then
        -- Hablando por TTS: cabeza y torso siguen ritmo expresivo
        local amp = 0.45 + 0.55 * Zelo.speech_energy
        tgt_head_rx = 4.0 + math.sin(t * 9.5) * 4.5 * amp
        tgt_head_rz = math.sin(t * 3.1) * 5.0 * amp
        tgt_torso_rx = -2.0 + math.sin(t * 4.8) * 1.5 * amp
        tgt_arm_r_rx = -4.0 + math.sin(t * 5.2) * 3.5 * amp
    end

    local p = Zelo.pose
    p.head_rx  = lerp(p.head_rx,  tgt_head_rx,  smooth)
    p.head_ry  = lerp(p.head_ry,  tgt_head_ry,  smooth)
    p.head_rz  = lerp(p.head_rz,  tgt_head_rz,  smooth)
    p.torso_rx = lerp(p.torso_rx, tgt_torso_rx, smooth)
    p.torso_tz = lerp(p.torso_tz, tgt_torso_tz, smooth)
    p.arm_r_rx = lerp(p.arm_r_rx, tgt_arm_r_rx, smooth)
    p.arm_r_rz = lerp(p.arm_r_rz, tgt_arm_r_rz, smooth)
    p.arm_l_rx = lerp(p.arm_l_rx, tgt_arm_l_rx, smooth)

    if set_node_transform then
        -- Pivotes anatomicos en espacio glTF Y-up (x, z_up, -y_forma)
        set_node_transform("character/head",  p.head_rx,  p.head_ry, p.head_rz,  0.0, 0.0,      0.0,  0.0,  1.12, -0.33)
        set_node_transform("character/torso", p.torso_rx, 0.0,       0.0,        0.0, p.torso_tz, 0.0,  0.0,  0.52, -0.35)
        set_node_transform("character/arm_r", p.arm_r_rx, 0.0,       p.arm_r_rz, 0.0, 0.0,      0.0,  0.19, 1.04, -0.33)
        set_node_transform("character/arm_l", p.arm_l_rx, 0.0,       0.0,        0.0, 0.0,      0.0, -0.19, 1.04, -0.33)
    end
end
