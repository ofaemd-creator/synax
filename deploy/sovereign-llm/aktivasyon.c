#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#if defined(__aarch64__) || defined(_M_ARM64)
#include <arm_neon.h>
#endif
#if defined(__APPLE__)
#include <dispatch/dispatch.h>
#include <unistd.h>
#endif

static inline bool synax_is_valid_f32(float v, uint32_t bound_u32) {
    uint32_t bits;
    memcpy(&bits, &v, sizeof(uint32_t));
    return (bits & 0x7FFFFFFFu) <= bound_u32;
}

static inline float synax_sqf(float x) {
    return x * x;
}

static inline float synax_cbef(float x) {
    return (x * x) * x;
}

static inline float synax_reluf(float x) {
    return isnan(x) ? NAN : (x > 0.0f ? x : 0.0f);
}

static inline float synax_minf(float x, float y) {
    if (isnan(x) || isnan(y)) return NAN;
    if (x == 0.0f && y == 0.0f) return (signbit(x) || signbit(y)) ? -0.0f : 0.0f;
    return x < y ? x : y;
}

static inline float synax_maxf(float x, float y) {
    if (isnan(x) || isnan(y)) return NAN;
    if (x == 0.0f && y == 0.0f) return (!signbit(x) || !signbit(y)) ? 0.0f : -0.0f;
    return x > y ? x : y;
}

static inline float synax_clampf(float x, float lo, float hi) {
    return synax_minf(synax_maxf(x, lo), hi);
}

static inline float synax_selectf(float cond, float val_true, float val_false) {
    return (cond > 0.0f) ? val_true : val_false;
}

/* Dendritic Summation & Reduction Primitives (Neumaier Compensated Accumulation) */
static inline float synax_dendritic_sum(const float* __restrict src, size_t n) {
    if (n == 0) return 0.0f;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float x = src[i];
        if (isnan(x)) return NAN;
        if (isinf(x)) { s += x; continue; }
        float t = s + x;
        if (fabsf(s) >= fabsf(x)) {
            c += (s - t) + x;
        } else {
            c += (x - t) + s;
        }
        s = t;
    }
    return s + c;
}

static inline float synax_dendritic_mean(const float* __restrict src, size_t n) {
    if (n == 0) return 0.0f;
    float s = synax_dendritic_sum(src, n);
    return s / (float)n;
}

static inline float synax_dendritic_l2_norm(const float* __restrict src, size_t n) {
    if (n == 0) return 0.0f;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float x = src[i];
        if (isnan(x)) return NAN;
        if (isinf(x)) return INFINITY;
        float sq = x * x;
        float t = s + sq;
        if (fabsf(s) >= fabsf(sq)) {
            c += (s - t) + sq;
        } else {
            c += (sq - t) + s;
        }
        s = t;
    }
    return sqrtf(s + c);
}

static inline float synax_dendritic_dot(const float* __restrict a, const float* __restrict b, size_t n) {
    if (n == 0) return 0.0f;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float bi = b ? b[i] : 0.0f;
        float prod = a[i] * bi;
        if (isnan(prod)) return NAN;
        float t = s + prod;
        if (fabsf(s) >= fabsf(prod)) {
            c += (s - t) + prod;
        } else {
            c += (prod - t) + s;
        }
        s = t;
    }
    return s + c;
}

static inline float synax_dendritic_sum_tracked(
    const float* __restrict src,
    size_t n,
    uint32_t bound_u32,
    float heal_val,
    int mode,
    size_t* out_healed
) {
    if (n == 0) {
        if (out_healed) *out_healed = 0;
        return 0.0f;
    }
    size_t healed = 0;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float x = src[i];
        bool bad = !synax_is_valid_f32(x, bound_u32);
        if (bad) {
            healed++;
            if (mode == 2) { if (out_healed) *out_healed = healed; return heal_val; }
            if (mode == 3) { if (out_healed) *out_healed = healed; return NAN; }
            if (mode == 1) { x = heal_val; }
        }
        if (isnan(x)) {
            if (out_healed) *out_healed = healed;
            return NAN;
        }
        if (isinf(x)) { s += x; continue; }
        float t = s + x;
        if (fabsf(s) >= fabsf(x)) {
            c += (s - t) + x;
        } else {
            c += (x - t) + s;
        }
        s = t;
    }
    if (out_healed) *out_healed = healed;
    return s + c;
}

static inline float synax_dendritic_mean_tracked(
    const float* __restrict src,
    size_t n,
    uint32_t bound_u32,
    float heal_val,
    int mode,
    size_t* out_healed
) {
    if (n == 0) {
        if (out_healed) *out_healed = 0;
        return 0.0f;
    }
    float s = synax_dendritic_sum_tracked(src, n, bound_u32, heal_val, mode, out_healed);
    if (isnan(s)) return NAN;
    return s / (float)n;
}

static inline float synax_dendritic_l2_norm_tracked(
    const float* __restrict src,
    size_t n,
    uint32_t bound_u32,
    float heal_val,
    int mode,
    size_t* out_healed
) {
    if (n == 0) {
        if (out_healed) *out_healed = 0;
        return 0.0f;
    }
    size_t healed = 0;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float x = src[i];
        bool bad = !synax_is_valid_f32(x, bound_u32);
        if (bad) {
            healed++;
            if (mode == 2) { if (out_healed) *out_healed = healed; return heal_val; }
            if (mode == 3) { if (out_healed) *out_healed = healed; return NAN; }
            if (mode == 1) { x = heal_val; }
        }
        if (isnan(x)) {
            if (out_healed) *out_healed = healed;
            return NAN;
        }
        if (isinf(x)) return INFINITY;
        float sq = x * x;
        float t = s + sq;
        if (fabsf(s) >= fabsf(sq)) {
            c += (s - t) + sq;
        } else {
            c += (sq - t) + s;
        }
        s = t;
    }
    if (out_healed) *out_healed = healed;
    return sqrtf(s + c);
}

static inline float synax_dendritic_dot_tracked(
    const float* __restrict a,
    const float* __restrict b,
    size_t n,
    uint32_t bound_u32,
    float heal_val,
    int mode,
    size_t* out_healed
) {
    if (n == 0) {
        if (out_healed) *out_healed = 0;
        return 0.0f;
    }
    size_t healed = 0;
    float s = 0.0f;
    float c = 0.0f;
    for (size_t i = 0; i < n; ++i) {
        float ai = a[i];
        float bi = b ? b[i] : 0.0f;
        bool bad_a = !synax_is_valid_f32(ai, bound_u32);
        bool bad_b = b ? !synax_is_valid_f32(bi, bound_u32) : false;
        if (bad_a) healed++;
        if (bad_b) healed++;
        if (bad_a || bad_b) {
            if (mode == 2) { if (out_healed) *out_healed = healed; return heal_val; }
            if (mode == 3) { if (out_healed) *out_healed = healed; return NAN; }
            if (mode == 1) {
                if (bad_a) ai = heal_val;
                if (bad_b) bi = heal_val;
            }
        }
        float prod = ai * bi;
        if (isnan(prod)) {
            if (out_healed) *out_healed = healed;
            return NAN;
        }
        float t = s + prod;
        if (fabsf(s) >= fabsf(prod)) {
            c += (s - t) + prod;
        } else {
            c += (prod - t) + s;
        }
        s = t;
    }
    if (out_healed) *out_healed = healed;
    return s + c;
}

#if defined(__aarch64__) || defined(_M_ARM64)
static inline float32x4_t synax_vsqq_f32(float32x4_t x) {
    return vmulq_f32(x, x);
}

static inline float32x4_t synax_vcbeq_f32(float32x4_t x) {
    return vmulq_f32(vmulq_f32(x, x), x);
}

/* IEEE-754 faithful ARM64 NEON expf (Cody-Waite range reduction + 2-step subnormal-safe scaling) */
static inline float32x4_t synax_vexpq_f32(float32x4_t x) {
    const float32x4_t inv_ln2 = vdupq_n_f32(1.4426950408889634f);
    const float32x4_t ln2_hi  = vdupq_n_f32(0.693145751953125f);
    const float32x4_t ln2_lo  = vdupq_n_f32(1.428606765330187e-06f);

    float32x4_t xc = vminq_f32(vmaxq_f32(x, vdupq_n_f32(-104.0f)), vdupq_n_f32(89.0f));
    float32x4_t fn = vrndnq_f32(vmulq_f32(xc, inv_ln2));
    float32x4_t r  = vfmsq_f32(xc, fn, ln2_hi);
    r = vfmsq_f32(r, fn, ln2_lo);

    float32x4_t p = vdupq_n_f32(1.3888889e-03f);
    p = vfmaq_f32(vdupq_n_f32(8.3333338e-03f), p, r);
    p = vfmaq_f32(vdupq_n_f32(4.1666668e-02f), p, r);
    p = vfmaq_f32(vdupq_n_f32(1.6666667e-01f), p, r);
    p = vfmaq_f32(vdupq_n_f32(5.0000000e-01f), p, r);
    p = vfmaq_f32(vdupq_n_f32(1.0000000e+00f), p, r);
    p = vfmaq_f32(vdupq_n_f32(1.0000000e+00f), p, r);

    int32x4_t ni = vcvtq_s32_f32(fn);
    int32x4_t n1 = vshrq_n_s32(ni, 1);
    int32x4_t n2 = vsubq_s32(ni, n1);
    float32x4_t s1 = vreinterpretq_f32_s32(vshlq_n_s32(vaddq_s32(n1, vdupq_n_s32(127)), 23));
    float32x4_t s2 = vreinterpretq_f32_s32(vshlq_n_s32(vaddq_s32(n2, vdupq_n_s32(127)), 23));
    float32x4_t res = vmulq_f32(vmulq_f32(p, s1), s2);

    uint32x4_t over_m  = vcgtq_f32(x, vdupq_n_f32(88.722839f));
    uint32x4_t under_m = vcltq_f32(x, vdupq_n_f32(-103.97208f));
    uint32x4_t nan_m   = vmvnq_u32(vceqq_f32(x, x));

    res = vbslq_f32(over_m, vdupq_n_f32(INFINITY), res);
    res = vbslq_f32(under_m, vdupq_n_f32(0.0f), res);
    res = vbslq_f32(nan_m, x, res);
    return res;
}

static inline float32x4_t synax_vsigmoidq_f32(float32x4_t x) {
    float32x4_t ex = synax_vexpq_f32(vnegq_f32(x));
    return vdivq_f32(vdupq_n_f32(1.0f), vaddq_f32(vdupq_n_f32(1.0f), ex));
}
#endif

void synax_kernel_tracked(const float* __restrict a,
                          const float* __restrict b,
                          float* __restrict out,
                          size_t n,
                          size_t* out_healed) {
    const float bias = 0.25f;
    const uint32_t bound_u32 = 0x7F7FFFFFu;
    (void)bias;
    (void)bound_u32;
    size_t healed = 0;
    #pragma clang loop vectorize(disable) unroll(disable)
    for (size_t i = 0; i < n; ++i) {
        float ai = a[i];
        float bi = b ? b[i] : 0.0f;
        if (!synax_is_valid_f32(ai, bound_u32)) { ai = 0.0f; healed++; }
        if (b && !synax_is_valid_f32(bi, bound_u32)) { bi = 0.0f; healed++; }
        float res = (ai * ((bi * 1.0f) + 1.0f));
        res = synax_clampf(res, 0.0f, 100000.0f);
        out[i] = res;
    }
    if (out_healed) *out_healed = healed;
}

void synax_kernel(const float* a, const float* b, float* out, size_t n) {
    synax_kernel_tracked(a, b, out, n, NULL);
}
