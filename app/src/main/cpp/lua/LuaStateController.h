#pragma once

#include <functional>
#include <string>
#include <unordered_map>

struct lua_State;

namespace zelo {

struct NodeTransform {
    float rx = 0.0f, ry = 0.0f, rz = 0.0f;
    float tx = 0.0f, ty = 0.0f, tz = 0.0f;
    float px = 0.0f, py = 0.0f, pz = 0.0f; // Pivot in meters
};

struct LightingState {
    float ambient[3] = {0.48f, 0.52f, 0.58f};
    float sun[3] = {0.98f, 0.95f, 0.88f};
    float lampIntensity = 0.0f;
    float bg[3] = {0.78f, 0.87f, 0.96f};
};

/**
 * Embebe Lua 5.4 para controlar la maquina de estados de Zelo,
 * sus transformaciones procedurales y la iluminacion Dia/Noche.
 */
class LuaStateController {
public:
    LuaStateController();
    ~LuaStateController();

    LuaStateController(const LuaStateController&) = delete;
    LuaStateController& operator=(const LuaStateController&) = delete;

    bool loadScriptFromMemory(const std::string& source, const std::string& chunkName = "zelo_fsm.lua");

    void setState(const std::string& stateName);
    void setTime(int hour, int minute);
    void setSpeechEnergy(float energy);
    void update(float dtSeconds);
    int getTargetFps() const;

    const LightingState& lighting() const { return lighting_; }
    const std::string& currentState() const { return stateName_; }
    const std::unordered_map<std::string, NodeTransform>& transforms() const { return transforms_; }

private:
    static int luaSetNodeTransform(lua_State* L);
    static int luaSetLighting(lua_State* L);

    lua_State* L_ = nullptr;
    std::string stateName_ = "IDLE";
    LightingState lighting_;
    std::unordered_map<std::string, NodeTransform> transforms_;
};

} // namespace zelo
