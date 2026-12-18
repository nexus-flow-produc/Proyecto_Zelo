#pragma once

#include "../lua/LuaStateController.h"
#include "Math3D.h"

#include <GLES3/gl3.h>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

namespace zelo {

struct GlPrimitive {
    GLuint vao = 0;
    GLuint vbo = 0;
    GLuint ebo = 0;
    GLsizei indexCount = 0;
    float baseColor[3] = {0.8f, 0.8f, 0.8f};
    float emissive[3] = {0.0f, 0.0f, 0.0f};
    bool hasTexture = false;
    bool hasColor = false;
    bool hasSkin = false;
};

struct AnimSamplerData {
    std::vector<float> times;
    std::vector<float> values; // 3 floats for T/S, 4 floats for R
};

struct AnimChannelData {
    int nodeIndex = -1;
    int pathType = 0; // 0=T, 1=R, 2=S
    AnimSamplerData sampler;
};

struct AnimClip {
    std::string name;
    float duration = 1.0f;
    std::vector<AnimChannelData> channels;
};

struct SkeletonNode {
    int parent = -1;
    Vec3 baseT{0, 0, 0};
    Quat baseR{0, 0, 0, 1};
    Vec3 baseS{1, 1, 1};
};

class GlRenderer {
public:
    GlRenderer() = default;
    ~GlRenderer();

    GlRenderer(const GlRenderer&) = delete;
    GlRenderer& operator=(const GlRenderer&) = delete;

    bool init(const std::vector<uint8_t>& glbBytes);
    void resize(int width, int height);
    void render(const LuaStateController& lua, float dtSeconds);

private:
    bool compileShaderProgram();
    void destroyGlResources();
    void evaluateAnimation(const std::string& clipName, float timeSec);

    GLuint program_ = 0;
    GLuint atlasTex_ = 0;

    GLint uMvpLoc_ = -1;
    GLint uModelLoc_ = -1;
    GLint uBaseColorLoc_ = -1;
    GLint uEmissiveLoc_ = -1;
    GLint uAmbientLoc_ = -1;
    GLint uSunColorLoc_ = -1;
    GLint uLampIntensityLoc_ = -1;
    GLint uHasTexLoc_ = -1;
    GLint uHasColorLoc_ = -1;
    GLint uHasSkinLoc_ = -1;
    GLint uAtlasTexLoc_ = -1;
    GLint uJointMatsLoc_ = -1;

    int width_ = 1;
    int height_ = 1;
    Mat4 proj_ = Mat4::identity();
    Mat4 view_ = Mat4::identity();
    std::vector<GlPrimitive> primitives_;

    // Skeleton & Animations
    std::vector<SkeletonNode> nodes_;
    std::vector<int> skinJoints_;
    std::vector<Mat4> inverseBindMatrices_;
    std::vector<Mat4> jointMatrices_;
    std::unordered_map<std::string, AnimClip> clips_;
    std::string currentClip_ = "anim_studying_idle";
    float animTime_ = 0.0f;
};

} // namespace zelo
