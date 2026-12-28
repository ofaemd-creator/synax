/* SX program çalışma zamanı. Üretilen C kodunun başına eklenir.
   shortcut: dizgi/yapı belleği program bitince bırakılır; uzun ömürlü sunucular için çöp toplayıcı gerekir. */
#include <dirent.h>
#include <errno.h>
#include <math.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#ifdef _WIN32 /* mingw-w64 */
#include <direct.h>
#define mkdir(y, m) _mkdir(y)
#define lstat stat
#define S_ISLNK(m) 0
__declspec(dllimport) int __stdcall MoveFileExA(const char *, const char *, unsigned long);
#define rename(a, b) (!MoveFileExA(a, b, 1)) /* 1: var olanın yerine geç, POSIX gibi */
#endif

typedef struct { const char *p; int64_t n; } sx_str;
#define SX_S(lit) ((sx_str){lit, sizeof(lit) - 1})

static const char *sx_file = "";
static _Noreturn void sx_panic(int line, const char *fmt, ...) {
    va_list a; va_start(a, fmt); fflush(stdout);
    fprintf(stderr, "%s:%d: çalışma hatası: ", sx_file, line); vfprintf(stderr, fmt, a); fputc('\n', stderr);
    exit(101);
}
static void *sx_check(void *p) { if (!p) { fputs("bellek yetmedi\n", stderr); exit(101); } return p; }
/* n öğelik diziyi (yeniden) ayırır; boyut çarpımı taşarsa küçük blok vermek yerine durur. */
static void *sx_array(void *eski, int64_t n, size_t boy) {
    size_t b; if (n < 0 || __builtin_mul_overflow((size_t)n, boy, &b) || b > INT64_MAX) return sx_check(NULL);
    return sx_check(realloc(eski, b ? b : 1)); }
static void *sx_alloc(size_t n) {
    static char *blok; static size_t kalan;
    n = (n + 15) & ~(size_t)15;
    if (n > 65536) return sx_check(calloc(1, n));
    if (n > kalan) { blok = sx_check(calloc(1, 1 << 20)); kalan = 1 << 20; }
    void *r = blok; blok += n; kalan -= n; return r;
}
static char *sx_cstr(sx_str s, int line) {
    if (memchr(s.p, 0, s.n)) sx_panic(line, "yol sıfır baytı içeremez");
    char *c = sx_alloc(s.n + 1); memcpy(c, s.p, s.n); return c;
}
static sx_str sx_copy(const char *p, int64_t n) { char *c = sx_alloc(n + 1); memcpy(c, p, n); return (sx_str){c, n}; }

/* Taşan tamsayı işlemi sessizce sarmaz, durur. */
#define SX_ARITH(ad, f) static inline int64_t sx_##ad(int64_t a, int64_t b, int line) { \
    int64_t r; if (__builtin_expect(f(a, b, &r), 0)) sx_panic(line, "tamsayı taşması"); return r; }
SX_ARITH(add, __builtin_add_overflow)
SX_ARITH(sub, __builtin_sub_overflow)
SX_ARITH(mul, __builtin_mul_overflow)
static inline int64_t sx_div(int64_t a, int64_t b, int line) {
    if (b == 0) sx_panic(line, "sıfıra bölme"); if (b == -1) return sx_sub(0, a, line); return a / b; }
static inline int64_t sx_mod(int64_t a, int64_t b, int line) {
    if (b == 0) sx_panic(line, "sıfıra bölme"); return b == -1 ? 0 : a % b; }
static inline int64_t sx_shl(int64_t a, int64_t b, int line) {
    if ((uint64_t)b > 63) sx_panic(line, "kaydırma 0..63 olmalı"); return (int64_t)((uint64_t)a << b); }
static inline int64_t sx_shr(int64_t a, int64_t b, int line) {
    if ((uint64_t)b > 63) sx_panic(line, "kaydırma 0..63 olmalı"); return a >> b; }
static int64_t sx_f2i(double f, int line) {
    if (!(f >= -9223372036854775808.0 && f < 9223372036854775808.0)) sx_panic(line, "sayı int'e sığmıyor"); return (int64_t)f; }

static bool sx_eq_str(sx_str a, sx_str b) { return a.n == b.n && !memcmp(a.p, b.p, a.n); }
static int sx_cmp_str(sx_str a, sx_str b) {
    int c = memcmp(a.p, b.p, a.n < b.n ? a.n : b.n); return c ? c : (a.n > b.n) - (a.n < b.n); }
static bool sx_eq_int(int64_t a, int64_t b) { return a == b; }
static uint64_t sx_hash_int(int64_t x) { uint64_t h = (uint64_t)x * 0x9E3779B97F4A7C15ull; return h ^ (h >> 32); }
static uint64_t sx_hash_str(sx_str s) {
    uint64_t h = 1469598103934665603ull; for (int64_t i = 0; i < s.n; i++) h = (h ^ (uint8_t)s.p[i]) * 1099511628211ull; return h ^ (h >> 32); }
static sx_str sx_cat(sx_str a, sx_str b) {
    char *c = sx_alloc(a.n + b.n + 1); memcpy(c, a.p, a.n); memcpy(c + a.n, b.p, b.n); return (sx_str){c, a.n + b.n}; }
static inline int64_t sx_at(sx_str s, int64_t i, int line) {
    if ((uint64_t)i >= (uint64_t)s.n) sx_panic(line, "indeks %lld, uzunluk %lld", (long long)i, (long long)s.n); return (uint8_t)s.p[i]; }
static void sx_range(int64_t a, int64_t b, int64_t n, int line) {
    if (a < 0 || b < a || b > n) sx_panic(line, "dilim %lld..%lld, uzunluk %lld", (long long)a, (long long)b, (long long)n); }
static sx_str sx_slice(sx_str s, int64_t a, int64_t b, int line) { sx_range(a, b, s.n, line); return (sx_str){s.p + a, b - a}; }
static int64_t sx_find(sx_str s, sx_str t) {
    for (int64_t i = 0; i + t.n <= s.n; i++) if (!memcmp(s.p + i, t.p, t.n)) return i; return -1; }
static bool sx_sp(char c) { return c == ' ' || (c >= 9 && c <= 13); }
static sx_str sx_trim(sx_str s) {
    while (s.n && sx_sp(*s.p)) s.p++, s.n--; while (s.n && sx_sp(s.p[s.n - 1])) s.n--; return s; }
static sx_str sx_chr(int64_t c, int line) {
    if (c < 0 || c > 255) sx_panic(line, "bayt 0..255 olmalı"); char k = (char)c; return sx_copy(&k, 1); }

static sx_str sx_str_str(sx_str s) { return s; }
static sx_str sx_str_bool(bool b) { return b ? SX_S("true") : SX_S("false"); }
static sx_str sx_str_int(int64_t x) { char t[32]; return sx_copy(t, snprintf(t, sizeof t, "%lld", (long long)x)); }
static sx_str sx_str_float(double x) {
    char t[40]; int n = 0; for (int h = 1; h <= 17; h++) { n = snprintf(t, sizeof t, "%.*g", h, x); if (strtod(t, 0) == x) break; }
    if (isfinite(x) && !strpbrk(t, ".e")) { t[n++] = '.'; t[n++] = '0'; } return sx_copy(t, n); }
static int64_t sx_int_str(sx_str s, int line) {
    char *c = sx_cstr(s, line), *e; errno = 0; long long v = strtoll(c, &e, 10);
    if (!*c || *e || errno) sx_panic(line, "tamsayı değil: '%s'", c); return v; }
static double sx_float_str(sx_str s, int line) {
    char *c = sx_cstr(s, line), *e; double v = strtod(c, &e); if (!*c || *e) sx_panic(line, "sayı değil: '%s'", c); return v; }

static void sx_put(FILE *f, sx_str s) { fwrite(s.p, 1, s.n, f); }
static sx_str sx_read(sx_str yol, int line) {
    char *c = sx_cstr(yol, line); struct stat st;
    if (!stat(c, &st) && S_ISDIR(st.st_mode)) sx_panic(line, "klasör dosya gibi okunamaz: %s", c);
    FILE *f = fopen(c, "rb"); if (!f) sx_panic(line, "%s okunamadı: %s", c, strerror(errno));
    size_t n = 0, k = 1 << 16, r; char *d = sx_check(malloc(k));
    while ((r = fread(d + n, 1, k - n, f))) if ((n += r) == k) d = sx_check(realloc(d, k *= 2));
    if (ferror(f)) sx_panic(line, "%s okunamadı", c); fclose(f); return (sx_str){d, (int64_t)n}; }
static void sx_write(sx_str yol, sx_str v, int line) {
    char *c = sx_cstr(yol, line); FILE *f = fopen(c, "wb"); if (!f) sx_panic(line, "%s yazılamadı: %s", c, strerror(errno));
    bool tamam = fwrite(v.p, 1, v.n, f) == (size_t)v.n; if (fclose(f) || !tamam) sx_panic(line, "%s yazılamadı: %s", c, strerror(errno)); }
static bool sx_exists(sx_str y, int line) { struct stat s; return !stat(sx_cstr(y, line), &s); }
static bool sx_is_dir(sx_str y, int line) { struct stat s; return !stat(sx_cstr(y, line), &s) && S_ISDIR(s.st_mode); }
static bool sx_is_link(sx_str y, int line) { struct stat s; return !lstat(sx_cstr(y, line), &s) && S_ISLNK(s.st_mode); }
static void sx_mkdir(sx_str y, int line) {
    char *c = sx_cstr(y, line);
    for (char *k = c + 1;; k++) if (*k == '/' || !*k) { char e = *k; *k = 0;
        if (*c && mkdir(c, 0777) && errno != EEXIST && errno != EISDIR) sx_panic(line, "%s oluşturulamadı: %s", c, strerror(errno));
        *k = e; if (!e) break; }
    if (!sx_is_dir(y, line)) sx_panic(line, "%s klasör değil", c); }
static void sx_rename(sx_str a, sx_str b, int line) {
    if (rename(sx_cstr(a, line), sx_cstr(b, line))) sx_panic(line, "ad değiştirilemedi: %s", strerror(errno)); }
static double sx_clock(void) { struct timespec t; timespec_get(&t, TIME_UTC); return t.tv_sec + t.tv_nsec / 1e9; }

#define SX_LIST(N, T) struct N { T *d; int64_t n, c; }; \
static N *N##_new(int64_t c) { N *l = sx_alloc(sizeof *l); l->c = c; if (c) l->d = sx_array(NULL, c, sizeof(T)); return l; } \
static inline void N##_push(N *l, T x) { \
    if (l->n == l->c) { l->c = l->c ? l->c * 2 : 8; l->d = sx_array(l->d, l->c, sizeof(T)); } l->d[l->n++] = x; } \
static inline T *N##_at(N *l, int64_t i, int line) { \
    if (__builtin_expect((uint64_t)i >= (uint64_t)l->n, 0)) sx_panic(line, "indeks %lld, uzunluk %lld", (long long)i, (long long)l->n); return l->d + i; } \
static T N##_pop(N *l, int line) { if (!l->n) sx_panic(line, "boş listeden pop"); return l->d[--l->n]; } \
static N *N##_fill(int64_t n, T x, int line) { if (n < 0) sx_panic(line, "negatif uzunluk"); \
    N *l = N##_new(n); for (int64_t i = 0; i < n; i++) l->d[i] = x; l->n = n; return l; } \
static N *N##_slice(N *l, int64_t a, int64_t b, int line) { sx_range(a, b, l->n, line); \
    N *r = N##_new(b - a); if (b > a) memcpy(r->d, l->d + a, (b - a) * sizeof(T)); r->n = b - a; return r; }

/* Anahtarlar eklenme sırasını korur; yineleme her makinede aynıdır. */
#define SX_MAP(N, K, V, H, EQ, LK) struct N { K *k; V *v; int64_t *t, n, c; }; \
static N *N##_new(void) { N *m = sx_alloc(sizeof *m); m->c = 8; m->k = sx_check(malloc(8 * sizeof(K))); \
    m->v = sx_check(malloc(8 * sizeof(V))); m->t = sx_check(calloc(16, 8)); return m; } \
static int64_t N##_yer(N *m, K k) { uint64_t mask = m->c * 2 - 1, i = H(k) & mask; \
    while (m->t[i] && !EQ(m->k[m->t[i] - 1], k)) i = (i + 1) & mask; return i; } \
static bool N##_has(N *m, K k) { return m->t[N##_yer(m, k)] != 0; } \
static V *N##_at(N *m, K k, int line) { int64_t j = m->t[N##_yer(m, k)]; if (!j) sx_panic(line, "sözlükte anahtar yok"); return m->v + j - 1; } \
static void N##_set(N *m, K k, V v) { int64_t i = N##_yer(m, k); if (m->t[i]) { m->v[m->t[i] - 1] = v; return; } \
    if (m->n == m->c) { m->c *= 2; m->k = sx_array(m->k, m->c, sizeof(K)); m->v = sx_array(m->v, m->c, sizeof(V)); \
        free(m->t); m->t = sx_check(calloc(m->c * 2, 8)); for (int64_t j = 0; j < m->n; j++) m->t[N##_yer(m, m->k[j])] = j + 1; i = N##_yer(m, k); } \
    m->k[m->n] = k; m->v[m->n] = v; m->t[i] = ++m->n; } \
static LK *N##_keys(N *m) { LK *l = LK##_new(m->n); memcpy(l->d, m->k, m->n * sizeof(K)); l->n = m->n; return l; }

static int sx_srt_int(const void *a, const void *b) { int64_t x = *(int64_t *)a, y = *(int64_t *)b; return (x > y) - (x < y); }
static int sx_srt_float(const void *a, const void *b) { double x = *(double *)a, y = *(double *)b;
    return isnan(x) || isnan(y) ? isnan(x) - isnan(y) : (x > y) - (x < y); }
static int sx_srt_str(const void *a, const void *b) { return sx_cmp_str(*(sx_str *)a, *(sx_str *)b); }

typedef struct L_str L_str; typedef struct L_u8 L_u8; typedef struct L_float L_float;
SX_LIST(L_str, sx_str)
SX_LIST(L_u8, uint8_t)
SX_LIST(L_float, double)
static L_str *sx_split(sx_str s, sx_str a, int line) {
    if (!a.n) sx_panic(line, "boş ayırıcı"); L_str *l = L_str_new(8);
    for (int64_t i; (i = sx_find(s, a)) >= 0; s.p += i + a.n, s.n -= i + a.n) L_str_push(l, (sx_str){s.p, i});
    L_str_push(l, s); return l; }
static sx_str sx_join(L_str *l, sx_str a) {
    int64_t n = 0; for (int64_t i = 0; i < l->n; i++) n += l->d[i].n + (i ? a.n : 0);
    char *c = sx_alloc(n + 1), *k = c;
    for (int64_t i = 0; i < l->n; i++) { if (i) { memcpy(k, a.p, a.n); k += a.n; } memcpy(k, l->d[i].p, l->d[i].n); k += l->d[i].n; }
    return (sx_str){c, n}; }
static L_u8 *sx_bytes(sx_str s) { L_u8 *l = L_u8_new(s.n); if (s.n) memcpy(l->d, s.p, s.n); l->n = s.n; return l; }
static sx_str sx_text(L_u8 *l) { return sx_copy((char *)l->d, l->n); }
static L_str *sx_list_dir(sx_str y, int line) {
    char *c = sx_cstr(y, line); DIR *d = opendir(c); if (!d) sx_panic(line, "%s açılamadı: %s", c, strerror(errno));
    L_str *l = L_str_new(8); struct dirent *e;
    while ((e = readdir(d))) if (strcmp(e->d_name, ".") && strcmp(e->d_name, "..")) L_str_push(l, sx_copy(e->d_name, strlen(e->d_name)));
    closedir(d); qsort(l->d, l->n, sizeof(sx_str), sx_srt_str); return l; }
typedef void (*sx_kernel_fn)(const float *, const float *, float *, size_t);
/* indirgeme: çekirdek (sum, mean...) yalnız tek değer yazar */
static L_float *sx_kernel_call(sx_kernel_fn f, L_float *a, L_float *b, bool indirgeme, int line) {
    if (a->n != b->n) sx_panic(line, "çekirdek girdileri aynı uzunlukta olmalı");
    int64_t n = a->n, m = indirgeme ? 1 : n; float *t = sx_array(NULL, n, 2 * sizeof(float)), *c = sx_check(calloc(m + 1, sizeof(float)));
    if (!n) m = 0;
    for (int64_t i = 0; i < n; i++) t[i] = (float)a->d[i], t[n + i] = (float)b->d[i];
    if (n) f(t, t + n, c, n); L_float *r = L_float_new(m);
    for (int64_t i = 0; i < m; i++) r->d[i] = c[i]; r->n = m; free(t); free(c); return r; }
