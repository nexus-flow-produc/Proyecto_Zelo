#include "LuaStateController.h"

extern "C" {
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"
}

namespace zelo {

LuaStateController::LuaStateController() {
    L_ = luaL_newstate();
    if (L_) {
        luaL_openlibs(L_);
        lua_pushlightuserdata(L_, this);
        lua_setfield(L_, LUA_REGISTRYINDEX, "zelo_ctrl");

        lua_register(L_, "set_node_transform", &LuaStateController::luaSetNodeTransform);
        lua_register(L_, "set_lighting", &LuaStateController::luaSetLighting);
    }
}

LuaStateController::~LuaStateController() {
    if (L_) {
        lua_close(L_);
        L_ = nullptr;
    }
}

bool LuaStateController::loadScriptFromMemory(const std::string& source, const std::string& chunkName) {
    if (!L_) return false;
    if (luaL_loadbuffer(L_, source.data(), source.size(), chunkName.c_str()) != LUA_OK) {
        lua_pop(L_, 1);
        return false;
    }
    if (lua_pcall(L_, 0, 0, 0) != LUA_OK) {
        lua_pop(L_, 1);
        return false;
    }
    return true;
}

void LuaStateController::setState(const std::string& stateName) {
    stateName_ = stateName;
    if (!L_) return;
    lua_getglobal(L_, "on_state_change");
    if (lua_isfunction(L_, -1)) {
        lua_pushlstring(L_, stateName.data(), stateName.size());
        if (lua_pcall(L_, 1, 0, 0) != LUA_OK) {
            lua_pop(L_, 1);
        }
    } else {
        lua_pop(L_, 1);
    }
}

void LuaStateController::setTime(int hour, int minute) {
    if (!L_) return;
    lua_getglobal(L_, "on_time_update");
    if (lua_isfunction(L_, -1)) {
        lua_pushinteger(L_, hour);
        lua_pushinteger(L_, minute);
        if (lua_pcall(L_, 2, 0, 0) != LUA_OK) {
            lua_pop(L_, 1);
        }
    } else {
        lua_pop(L_, 1);
    }
}

void LuaStateController::setSpeechEnergy(float energy) {
    if (!L_) return;
    lua_getglobal(L_, "on_speech_energy");
    if (lua_isfunction(L_, -1)) {
        lua_pushnumber(L_, static_cast<lua_Number>(energy));
        if (lua_pcall(L_, 1, 0, 0) != LUA_OK) {
            lua_pop(L_, 1);
        }
    } else {
        lua_pop(L_, 1);
    }
}

void LuaStateController::update(float dtSeconds) {
    if (!L_) return;
    lua_getglobal(L_, "on_update");
    if (lua_isfunction(L_, -1)) {
        lua_pushnumber(L_, static_cast<lua_Number>(dtSeconds));
        if (lua_pcall(L_, 1, 0, 0) != LUA_OK) {
            lua_pop(L_, 1);
        }
    } else {
        lua_pop(L_, 1);
    }
}

int LuaStateController::getTargetFps() const {
    if (!L_) return 30;
    lua_getglobal(L_, "get_target_fps");
    if (lua_isfunction(L_, -1)) {
        if (lua_pcall(L_, 0, 1, 0) == LUA_OK) {
            int fps = static_cast<int>(lua_tointeger(L_, -1));
            lua_pop(L_, 1);
            return fps > 0 ? fps : 30;
        }
        lua_pop(L_, 1);
    } else {
        lua_pop(L_, 1);
    }
    return 30;
}

int LuaStateController::luaSetNodeTransform(lua_State* L) {
    lua_getfield(L, LUA_REGISTRYINDEX, "zelo_ctrl");
    auto* self = static_cast<LuaStateController*>(lua_touserdata(L, -1));
    lua_pop(L, 1);
    if (!self) return 0;

    const char* name = luaL_checkstring(L, 1);
    NodeTransform t;
    t.rx = static_cast<float>(luaL_checknumber(L, 2));
    t.ry = static_cast<float>(luaL_checknumber(L, 3));
    t.rz = static_cast<float>(luaL_checknumber(L, 4));
    t.tx = static_cast<float>(luaL_checknumber(L, 5));
    t.ty = static_cast<float>(luaL_checknumber(L, 6));
    t.tz = static_cast<float>(luaL_checknumber(L, 7));
    t.px = static_cast<float>(luaL_checknumber(L, 8));
    t.py = static_cast<float>(luaL_checknumber(L, 9));
    t.pz = static_cast<float>(luaL_checknumber(L, 10));
    self->transforms_[name] = t;
    return 0;
}

int LuaStateController::luaSetLighting(lua_State* L) {
    lua_getfield(L, LUA_REGISTRYINDEX, "zelo_ctrl");
    auto* self = static_cast<LuaStateController*>(lua_touserdata(L, -1));
    lua_pop(L, 1);
    if (!self) return 0;

    self->lighting_.ambient[0] = static_cast<float>(luaL_checknumber(L, 1));
    self->lighting_.ambient[1] = static_cast<float>(luaL_checknumber(L, 2));
    self->lighting_.ambient[2] = static_cast<float>(luaL_checknumber(L, 3));
    self->lighting_.sun[0] = static_cast<float>(luaL_checknumber(L, 4));
    self->lighting_.sun[1] = static_cast<float>(luaL_checknumber(L, 5));
    self->lighting_.sun[2] = static_cast<float>(luaL_checknumber(L, 6));
    self->lighting_.lampIntensity = static_cast<float>(luaL_checknumber(L, 7));
    self->lighting_.bg[0] = static_cast<float>(luaL_checknumber(L, 8));
    self->lighting_.bg[1] = static_cast<float>(luaL_checknumber(L, 9));
    self->lighting_.bg[2] = static_cast<float>(luaL_checknumber(L, 10));
    return 0;
}

} // namespace zelo
