#include "GlRenderer.h"

#define CGLTF_IMPLEMENTATION
#include "../third_party/cgltf/cgltf.h"

#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#include "../third_party/stb/stb_image.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace zelo {

namespace {

constexpr int kMaxJoints = 32;

constexpr const char* kVertexShader = R"(#version 300 es
precision mediump float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aUV;
layout(location = 3) in vec4 aJoints;
layout(location = 4) in vec4 aWeights;
layout(location = 5) in vec3 aColor;

uniform mat4 uMVP;
uniform mat4 uModel;
uniform int uHasSkin;
uniform mat4 uJointMatrices[32];

out vec3 vWorldPos;
out vec3 vNormal;
out vec2 vUV;
out vec3 vColor;

void main() {
    vec4 pos = vec4(aPos, 1.0);
    vec3 norm = aNormal;

    if (uHasSkin == 1) {
        ivec4 j = ivec4(aJoints + 0.5);
        mat4 skinMat =
            aWeights.x * uJointMatrices[j.x] +
            aWeights.y * uJointMatrices[j.y] +
            aWeights.z * uJointMatrices[j.z] +
            aWeights.w * uJointMatrices[j.w];
        pos = skinMat * pos;
        norm = mat3(skinMat) * norm;
    }

    vec4 worldPos = uModel * pos;
    vWorldPos = worldPos.xyz;
    vNormal = mat3(uModel) * norm;
    vUV = aUV;
    vColor = aColor;
    gl_Position = uMVP * pos;
}
)";

constexpr const char* kFragmentShader = R"(#version 300 es
precision mediump float;

in vec3 vWorldPos;
in vec3 vNormal;
in vec2 vUV;
in vec3 vColor;

uniform vec3 uBaseColor;
uniform vec3 uEmissive;
uniform vec3 uAmbient;
uniform vec3 uSunColor;
uniform float uLampIntensity;
uniform int uHasTex;
uniform int uHasColor;
uniform sampler2D uAtlasTex;

out vec4 fragColor;

void main() {
    vec3 baseCol = uBaseColor;
    if (uHasTex == 1) {
        baseCol = texture(uAtlasTex, vUV).rgb;
    } else if (uHasColor == 1) {
        baseCol = vColor;
    }

    vec3 n = normalize(vNormal);
    vec3 sunDir = normalize(vec3(0.45, 0.80, 0.45));
    float sunDiff = max(dot(n, sunDir), 0.0);

    // Luz puntual calida de la lampara de escritorio
    vec3 lampPos = vec3(-0.50, 0.96, 0.35);
    vec3 toLamp = lampPos - vWorldPos;
    float dist = length(toLamp);
    vec3 lampDir = toLamp / max(dist, 0.001);
    float atten = 1.0 / (1.0 + 1.5 * dist + 1.8 * dist * dist);
    float lampDiff = max(dot(n, lampDir), 0.0) * atten * (0.35 + 1.9 * uLampIntensity);
    vec3 lampColor = vec3(1.0, 0.78, 0.45) * lampDiff;

    vec3 lit = baseCol * (uAmbient + uSunColor * sunDiff * 0.85 + lampColor);
    vec3 finalColor = lit + uEmissive * (0.45 + 0.95 * uLampIntensity);

    finalColor = finalColor / (finalColor + vec3(1.0));
    finalColor = pow(finalColor, vec3(1.0 / 2.2));
    fragColor = vec4(finalColor, 1.0);
}
)";

GLuint compileStage(GLenum type, const char* src) {
    GLuint s = glCreateShader(type);
    glShaderSource(s, 1, &src, nullptr);
    glCompileShader(s);
    GLint ok = 0;
    glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        glDeleteShader(s);
        return 0;
    }
    return s;
}

struct SkinnedVertex {
    float px, py, pz;
    float nx, ny, nz;
    float u, v;
    float j0, j1, j2, j3;
    float w0, w1, w2, w3;
    float r, g, b;
};

Vec3 sampleVec3(const AnimSamplerData& s, float t) {
    if (s.times.empty()) return {0, 0, 0};
    if (t <= s.times.front() || s.times.size() == 1) {
        return {s.values[0], s.values[1], s.values[2]};
    }
    if (t >= s.times.back()) {
        size_t i = (s.times.size() - 1) * 3;
        return {s.values[i], s.values[i + 1], s.values[i + 2]};
    }
    auto it = std::upper_bound(s.times.begin(), s.times.end(), t);
    size_t idx1 = static_cast<size_t>(it - s.times.begin());
    size_t idx0 = idx1 - 1;
    float span = std::max(s.times[idx1] - s.times[idx0], 1e-6f);
    float f = (t - s.times[idx0]) / span;
    const float* a = &s.values[idx0 * 3];
    const float* b = &s.values[idx1 * 3];
    return {a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f};
}

Quat sampleQuat(const AnimSamplerData& s, float t) {
    if (s.times.empty()) return {0, 0, 0, 1};
    if (t <= s.times.front() || s.times.size() == 1) {
        return Quat::normalize({s.values[0], s.values[1], s.values[2], s.values[3]});
    }
    if (t >= s.times.back()) {
        size_t i = (s.times.size() - 1) * 4;
        return Quat::normalize({s.values[i], s.values[i + 1], s.values[i + 2], s.values[i + 3]});
    }
    auto it = std::upper_bound(s.times.begin(), s.times.end(), t);
    size_t idx1 = static_cast<size_t>(it - s.times.begin());
    size_t idx0 = idx1 - 1;
    float span = std::max(s.times[idx1] - s.times[idx0], 1e-6f);
    float f = (t - s.times[idx0]) / span;
    const float* a = &s.values[idx0 * 4];
    const float* b = &s.values[idx1 * 4];
    return Quat::slerp({a[0], a[1], a[2], a[3]}, {b[0], b[1], b[2], b[3]}, f);
}

void collectMeshPrimitives(
    const cgltf_data* data,
    const cgltf_node* node,
    bool hasAtlasTex,
    std::vector<GlPrimitive>& out
) {
    if (node->mesh) {
        const bool isSkinned = (node->skin != nullptr);
        for (cgltf_size p = 0; p < node->mesh->primitives_count; ++p) {
            const cgltf_primitive& prim = node->mesh->primitives[p];
            if (prim.type != cgltf_primitive_type_triangles) continue;

            const cgltf_accessor* posAcc = nullptr;
            const cgltf_accessor* normAcc = nullptr;
            const cgltf_accessor* uvAcc = nullptr;
            const cgltf_accessor* jntAcc = nullptr;
            const cgltf_accessor* wgtAcc = nullptr;
            const cgltf_accessor* colAcc = nullptr;

            for (cgltf_size a = 0; a < prim.attributes_count; ++a) {
                const auto& attr = prim.attributes[a];
                if (attr.type == cgltf_attribute_type_position) posAcc = attr.data;
                else if (attr.type == cgltf_attribute_type_normal) normAcc = attr.data;
                else if (attr.type == cgltf_attribute_type_texcoord && attr.index == 0) uvAcc = attr.data;
                else if (attr.type == cgltf_attribute_type_joints && attr.index == 0) jntAcc = attr.data;
                else if (attr.type == cgltf_attribute_type_weights && attr.index == 0) wgtAcc = attr.data;
                else if (attr.type == cgltf_attribute_type_color && attr.index == 0) colAcc = attr.data;
            }
            if (!posAcc) continue;

            std::vector<SkinnedVertex> verts(posAcc->count);
            for (cgltf_size i = 0; i < posAcc->count; ++i) {
                float pos[3] = {0, 0, 0}, norm[3] = {0, 1, 0}, uv[2] = {0, 0};
                cgltf_uint jnts[4] = {0, 0, 0, 0};
                float wgts[4] = {1, 0, 0, 0};
                float col[4] = {1, 1, 1, 1};
                cgltf_accessor_read_float(posAcc, i, pos, 3);
                if (normAcc) cgltf_accessor_read_float(normAcc, i, norm, 3);
                if (uvAcc) cgltf_accessor_read_float(uvAcc, i, uv, 2);
                if (jntAcc) cgltf_accessor_read_uint(jntAcc, i, jnts, 4);
                if (wgtAcc) cgltf_accessor_read_float(wgtAcc, i, wgts, 4);
                if (colAcc) cgltf_accessor_read_float(colAcc, i, col, 4);

                verts[i] = {
                    pos[0], pos[1], pos[2],
                    norm[0], norm[1], norm[2],
                    uv[0], uv[1],
                    static_cast<float>(jnts[0]), static_cast<float>(jnts[1]),
                    static_cast<float>(jnts[2]), static_cast<float>(jnts[3]),
                    wgts[0], wgts[1], wgts[2], wgts[3],
                    col[0], col[1], col[2]
                };
            }

            std::vector<uint32_t> indices;
            if (prim.indices) {
                indices.resize(prim.indices->count);
                for (cgltf_size i = 0; i < prim.indices->count; ++i) {
                    indices[i] = static_cast<uint32_t>(cgltf_accessor_read_index(prim.indices, i));
                }
            } else {
                indices.resize(verts.size());
                for (size_t i = 0; i < verts.size(); ++i) indices[i] = static_cast<uint32_t>(i);
            }

            GlPrimitive gp;
            gp.indexCount = static_cast<GLsizei>(indices.size());
            gp.hasSkin = isSkinned && jntAcc != nullptr && wgtAcc != nullptr;
            gp.hasColor = (colAcc != nullptr);

            if (prim.material) {
                if (prim.material->has_pbr_metallic_roughness) {
                    const auto& mr = prim.material->pbr_metallic_roughness;
                    gp.baseColor[0] = mr.base_color_factor[0];
                    gp.baseColor[1] = mr.base_color_factor[1];
                    gp.baseColor[2] = mr.base_color_factor[2];
                    gp.hasTexture = hasAtlasTex && (mr.base_color_texture.texture != nullptr) && (uvAcc != nullptr);
                }
                gp.emissive[0] = prim.material->emissive_factor[0];
                gp.emissive[1] = prim.material->emissive_factor[1];
                gp.emissive[2] = prim.material->emissive_factor[2];
            }

            glGenVertexArrays(1, &gp.vao);
            glGenBuffers(1, &gp.vbo);
            glGenBuffers(1, &gp.ebo);

            glBindVertexArray(gp.vao);
            glBindBuffer(GL_ARRAY_BUFFER, gp.vbo);
            glBufferData(GL_ARRAY_BUFFER, verts.size() * sizeof(SkinnedVertex), verts.data(), GL_STATIC_DRAW);

            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, gp.ebo);
            glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.size() * sizeof(uint32_t), indices.data(), GL_STATIC_DRAW);

            constexpr GLsizei stride = sizeof(SkinnedVertex);
            glEnableVertexAttribArray(0);
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(0));
            glEnableVertexAttribArray(1);
            glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(3 * sizeof(float)));
            glEnableVertexAttribArray(2);
            glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(6 * sizeof(float)));
            glEnableVertexAttribArray(3);
            glVertexAttribPointer(3, 4, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(8 * sizeof(float)));
            glEnableVertexAttribArray(4);
            glVertexAttribPointer(4, 4, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(12 * sizeof(float)));
            glEnableVertexAttribArray(5);
            glVertexAttribPointer(5, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<void*>(16 * sizeof(float)));
            glBindVertexArray(0);

            out.push_back(gp);
        }
    }

    for (cgltf_size c = 0; c < node->children_count; ++c) {
        collectMeshPrimitives(data, node->children[c], hasAtlasTex, out);
    }
}

} // namespace

GlRenderer::~GlRenderer() {
    destroyGlResources();
}

void GlRenderer::destroyGlResources() {
    for (auto& p : primitives_) {
        if (p.ebo) glDeleteBuffers(1, &p.ebo);
        if (p.vbo) glDeleteBuffers(1, &p.vbo);
        if (p.vao) glDeleteVertexArrays(1, &p.vao);
    }
    primitives_.clear();
    if (atlasTex_) {
        glDeleteTextures(1, &atlasTex_);
        atlasTex_ = 0;
    }
    if (program_) {
        glDeleteProgram(program_);
        program_ = 0;
    }
}

bool GlRenderer::compileShaderProgram() {
    GLuint vs = compileStage(GL_VERTEX_SHADER, kVertexShader);
    GLuint fs = compileStage(GL_FRAGMENT_SHADER, kFragmentShader);
    if (!vs || !fs) {
        if (vs) glDeleteShader(vs);
        if (fs) glDeleteShader(fs);
        return false;
    }
    program_ = glCreateProgram();
    glAttachShader(program_, vs);
    glAttachShader(program_, fs);
    glLinkProgram(program_);
    glDeleteShader(vs);
    glDeleteShader(fs);

    GLint linked = 0;
    glGetProgramiv(program_, GL_LINK_STATUS, &linked);
    if (!linked) {
        glDeleteProgram(program_);
        program_ = 0;
        return false;
    }

    uMvpLoc_ = glGetUniformLocation(program_, "uMVP");
    uModelLoc_ = glGetUniformLocation(program_, "uModel");
    uBaseColorLoc_ = glGetUniformLocation(program_, "uBaseColor");
    uEmissiveLoc_ = glGetUniformLocation(program_, "uEmissive");
    uAmbientLoc_ = glGetUniformLocation(program_, "uAmbient");
    uSunColorLoc_ = glGetUniformLocation(program_, "uSunColor");
    uLampIntensityLoc_ = glGetUniformLocation(program_, "uLampIntensity");
    uHasTexLoc_ = glGetUniformLocation(program_, "uHasTex");
    uHasColorLoc_ = glGetUniformLocation(program_, "uHasColor");
    uHasSkinLoc_ = glGetUniformLocation(program_, "uHasSkin");
    uAtlasTexLoc_ = glGetUniformLocation(program_, "uAtlasTex");
    uJointMatsLoc_ = glGetUniformLocation(program_, "uJointMatrices");
    return true;
}

bool GlRenderer::init(const std::vector<uint8_t>& glbBytes) {
    destroyGlResources();
    if (!compileShaderProgram()) return false;

    cgltf_options options{};
    cgltf_data* data = nullptr;
    if (cgltf_parse(&options, glbBytes.data(), glbBytes.size(), &data) != cgltf_result_success) {
        return false;
    }
    if (cgltf_load_buffers(&options, data, nullptr) != cgltf_result_success) {
        cgltf_free(data);
        return false;
    }

    // 1. Cargar textura PNG del atlas si existe
    bool hasAtlasTex = false;
    if (data->images_count > 0 && data->images[0].buffer_view) {
        const cgltf_buffer_view* bv = data->images[0].buffer_view;
        const uint8_t* pngData = static_cast<const uint8_t*>(bv->buffer->data) + bv->offset;
        int w = 0, h = 0, comp = 0;
        unsigned char* rgba = stbi_load_from_memory(pngData, static_cast<int>(bv->size), &w, &h, &comp, 4);
        if (rgba) {
            glGenTextures(1, &atlasTex_);
            glBindTexture(GL_TEXTURE_2D, atlasTex_);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba);
            stbi_image_free(rgba);
            hasAtlasTex = true;
        }
    }

    // 2. Cargar jerarquia de nodos para esqueleto
    nodes_.assign(data->nodes_count, SkeletonNode{});
    for (cgltf_size i = 0; i < data->nodes_count; ++i) {
        const cgltf_node& n = data->nodes[i];
        if (n.parent) nodes_[i].parent = static_cast<int>(n.parent - data->nodes);
        if (n.has_translation) nodes_[i].baseT = {n.translation[0], n.translation[1], n.translation[2]};
        if (n.has_rotation) nodes_[i].baseR = {n.rotation[0], n.rotation[1], n.rotation[2], n.rotation[3]};
        if (n.has_scale) nodes_[i].baseS = {n.scale[0], n.scale[1], n.scale[2]};
    }

    // 3. Cargar Skin + InverseBindMatrices
    skinJoints_.clear();
    inverseBindMatrices_.clear();
    if (data->skins_count > 0) {
        const cgltf_skin& sk = data->skins[0];
        const size_t jCount = std::min<size_t>(sk.joints_count, kMaxJoints);
        skinJoints_.resize(jCount);
        inverseBindMatrices_.resize(jCount, Mat4::identity());
        for (size_t j = 0; j < jCount; ++j) {
            skinJoints_[j] = static_cast<int>(sk.joints[j] - data->nodes);
            if (sk.inverse_bind_matrices) {
                cgltf_accessor_read_float(sk.inverse_bind_matrices, j, inverseBindMatrices_[j].m, 16);
            }
        }
    }
    jointMatrices_.assign(kMaxJoints, Mat4::identity());

    // 4. Cargar las 5 animaciones embebidas
    clips_.clear();
    for (cgltf_size a = 0; a < data->animations_count; ++a) {
        const cgltf_animation& anim = data->animations[a];
        AnimClip clip;
        clip.name = anim.name ? anim.name : ("anim_" + std::to_string(a));
        float maxT = 0.0f;

        for (cgltf_size c = 0; c < anim.channels_count; ++c) {
            const cgltf_animation_channel& ch = anim.channels[c];
            if (!ch.target_node || !ch.sampler) continue;
            int pathType = -1;
            if (ch.target_path == cgltf_animation_path_type_translation) pathType = 0;
            else if (ch.target_path == cgltf_animation_path_type_rotation) pathType = 1;
            else if (ch.target_path == cgltf_animation_path_type_scale) pathType = 2;
            if (pathType < 0) continue;

            AnimChannelData cd;
            cd.nodeIndex = static_cast<int>(ch.target_node - data->nodes);
            cd.pathType = pathType;

            const cgltf_accessor* inAcc = ch.sampler->input;
            const cgltf_accessor* outAcc = ch.sampler->output;
            cd.sampler.times.resize(inAcc->count);
            for (cgltf_size k = 0; k < inAcc->count; ++k) {
                cgltf_accessor_read_float(inAcc, k, &cd.sampler.times[k], 1);
                maxT = std::max(maxT, cd.sampler.times[k]);
            }
            const size_t comps = (pathType == 1) ? 4 : 3;
            cd.sampler.values.resize(outAcc->count * comps);
            for (cgltf_size k = 0; k < outAcc->count; ++k) {
                cgltf_accessor_read_float(outAcc, k, &cd.sampler.values[k * comps], comps);
            }
            clip.channels.push_back(std::move(cd));
        }
        clip.duration = std::max(maxT, 0.1f);
        clips_[clip.name] = std::move(clip);
    }

    // 5. Cargar mallas
    if (data->scene) {
        for (cgltf_size i = 0; i < data->scene->nodes_count; ++i) {
            collectMeshPrimitives(data, data->scene->nodes[i], hasAtlasTex, primitives_);
        }
    }
    cgltf_free(data);

    glEnable(GL_DEPTH_TEST);
    glEnable(GL_CULL_FACE);
    glCullFace(GL_BACK);

    // Camara frontal-derecha encuadrando a Airi de cintura para arriba en el escritorio + ventana
    view_ = Mat4::lookAt({0.58f, 1.38f, 1.88f}, {0.0f, 0.86f, -0.10f}, {0.0f, 1.0f, 0.0f});
    return !primitives_.empty();
}

void GlRenderer::evaluateAnimation(const std::string& clipName, float timeSec) {
    if (nodes_.empty() || skinJoints_.empty()) return;

    std::vector<Vec3> T(nodes_.size());
    std::vector<Quat> R(nodes_.size());
    std::vector<Vec3> S(nodes_.size());
    for (size_t i = 0; i < nodes_.size(); ++i) {
        T[i] = nodes_[i].baseT;
        R[i] = nodes_[i].baseR;
        S[i] = nodes_[i].baseS;
    }

    auto it = clips_.find(clipName);
    if (it == clips_.end() && !clips_.empty()) {
        it = clips_.begin();
    }
    if (it != clips_.end()) {
        const AnimClip& clip = it->second;
        float t = std::fmod(timeSec, clip.duration);
        for (const auto& ch : clip.channels) {
            if (ch.nodeIndex < 0 || static_cast<size_t>(ch.nodeIndex) >= nodes_.size()) continue;
            if (ch.pathType == 0) T[ch.nodeIndex] = sampleVec3(ch.sampler, t);
            else if (ch.pathType == 1) R[ch.nodeIndex] = sampleQuat(ch.sampler, t);
            else if (ch.pathType == 2) S[ch.nodeIndex] = sampleVec3(ch.sampler, t);
        }
    }

    std::vector<Mat4> world(nodes_.size(), Mat4::identity());
    std::vector<bool> computed(nodes_.size(), false);
    auto computeWorld = [&](auto& self, int idx) -> const Mat4& {
        if (computed[idx]) return world[idx];
        Mat4 local = Mat4::composeTRS(T[idx], R[idx], S[idx]);
        if (nodes_[idx].parent >= 0) {
            world[idx] = Mat4::multiply(self(self, nodes_[idx].parent), local);
        } else {
            world[idx] = local;
        }
        computed[idx] = true;
        return world[idx];
    };

    for (size_t j = 0; j < skinJoints_.size(); ++j) {
        int nodeIdx = skinJoints_[j];
        const Mat4& w = computeWorld(computeWorld, nodeIdx);
        jointMatrices_[j] = Mat4::multiply(w, inverseBindMatrices_[j]);
    }
}

void GlRenderer::resize(int width, int height) {
    width_ = width > 0 ? width : 1;
    height_ = height > 0 ? height : 1;
    glViewport(0, 0, width_, height_);
    float aspect = static_cast<float>(width_) / static_cast<float>(height_);
    proj_ = Mat4::perspective(48.0f, aspect, 0.1f, 30.0f);
}

void GlRenderer::render(const LuaStateController& lua, float dtSeconds) {
    const auto& light = lua.lighting();
    glClearColor(light.bg[0], light.bg[1], light.bg[2], 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

    if (!program_) return;

    // Mapear estado Lua -> clip de animacion de Airi
    std::string targetClip = "anim_studying_idle";
    const std::string& st = lua.currentState();
    if (st == "LISTENING" || st == "SPEAKING") targetClip = "anim_chat_greet";
    else if (st == "THINKING") targetClip = "anim_thinking";
    if (targetClip != currentClip_) {
        currentClip_ = targetClip;
        animTime_ = 0.0f;
    } else {
        animTime_ += dtSeconds;
    }
    evaluateAnimation(currentClip_, animTime_);

    glUseProgram(program_);
    glUniform3fv(uAmbientLoc_, 1, light.ambient);
    glUniform3fv(uSunColorLoc_, 1, light.sun);
    glUniform1f(uLampIntensityLoc_, light.lampIntensity);

    if (atlasTex_) {
        glActiveTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D, atlasTex_);
        glUniform1i(uAtlasTexLoc_, 0);
    }
    glUniformMatrix4fv(uJointMatsLoc_, kMaxJoints, GL_FALSE, jointMatrices_[0].m);

    const Mat4 model = Mat4::identity();
    const Mat4 mvp = Mat4::multiply(proj_, view_);
    glUniformMatrix4fv(uModelLoc_, 1, GL_FALSE, model.m);
    glUniformMatrix4fv(uMvpLoc_, 1, GL_FALSE, mvp.m);

    for (const auto& prim : primitives_) {
        glUniform3fv(uBaseColorLoc_, 1, prim.baseColor);
        glUniform3fv(uEmissiveLoc_, 1, prim.emissive);
        glUniform1i(uHasTexLoc_, prim.hasTexture ? 1 : 0);
        glUniform1i(uHasColorLoc_, prim.hasColor ? 1 : 0);
        glUniform1i(uHasSkinLoc_, prim.hasSkin ? 1 : 0);

        glBindVertexArray(prim.vao);
        glDrawElements(GL_TRIANGLES, prim.indexCount, GL_UNSIGNED_INT, nullptr);
    }
    glBindVertexArray(0);
}

} // namespace zelo
