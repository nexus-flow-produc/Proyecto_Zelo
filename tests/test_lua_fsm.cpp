#include "../app/src/main/cpp/lua/LuaStateController.h"

#include <cassert>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>

int main() {
    std::ifstream ifs("app/src/main/assets/scripts/zelo_fsm.lua");
    assert(ifs.is_open() && "No se encontro zelo_fsm.lua");
    std::ostringstream ss;
    ss << ifs.rdbuf();

    zelo::LuaStateController ctrl;
    assert(ctrl.loadScriptFromMemory(ss.str()));

    // 1. Verificar Modo Dia (12:00)
    ctrl.setTime(12, 0);
    assert(std::fabs(ctrl.lighting().lampIntensity - 0.0f) < 1e-4f);
    assert(ctrl.lighting().bg[2] > 0.8f);

    // 2. Verificar Atardecer (18:15)
    ctrl.setTime(18, 15);
    assert(ctrl.lighting().lampIntensity > 0.1f && ctrl.lighting().lampIntensity < 0.7f);

    // 3. Verificar Modo Noche (22:30)
    ctrl.setTime(22, 30);
    assert(std::fabs(ctrl.lighting().lampIntensity - 1.0f) < 1e-4f);
    assert(ctrl.lighting().bg[0] < 0.1f);

    // 4. Verificar Estados y FPS adaptativo
    ctrl.setState("IDLE");
    ctrl.update(0.033f);
    assert(ctrl.getTargetFps() == 30);
    assert(ctrl.transforms().count("character/head") == 1);
    assert(ctrl.transforms().count("character/torso") == 1);
    assert(ctrl.transforms().count("character/arm_r") == 1);
    assert(ctrl.transforms().count("character/arm_l") == 1);

    ctrl.setState("LISTENING");
    ctrl.update(0.016f);
    assert(ctrl.getTargetFps() == 60);

    ctrl.setState("SPEAKING");
    ctrl.setSpeechEnergy(0.8f);
    ctrl.update(0.016f);
    assert(ctrl.getTargetFps() == 60);

    std::cout << "ALL LUA FSM + DAY/NIGHT TESTS PASSED\n";
    return 0;
}
