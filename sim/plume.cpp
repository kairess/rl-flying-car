// Turbulent nitrogen plumes: many small puffs that follow the self-similar decay of a free jet, spread along the ground, avoid boxes, and are splatted to a density grid.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
#include <dispatch/dispatch.h>
struct P { float x, y, z, vx, vy, vz, s, age, r, m, tau, wall; };
struct Box { float cx, cy, cz, hx, hy, hz; };
struct Sys { std::vector<P> p; std::vector<Box> b; uint64_t rs = 88172645463325252ull; float t = 0; float K[28][8]; float wind[3] = {0, 0, 0}; };
static inline float rnd(uint64_t& s) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return (float)((s >> 11) * (1.0 / 9007199254740992.0)); }
static inline float gs(uint64_t& s) { float a = rnd(s) + 1e-7f, b = rnd(s); return std::sqrt(-2 * std::log(a)) * std::cos(6.2831853f * b); }
extern "C" {
void* pl_new(uint64_t seed) {
  Sys* S = new Sys; S->rs ^= seed * 0x9E3779B97F4A7C15ull; for (int i = 0; i < 9; i++) rnd(S->rs);
  for (int k = 0; k < 28; k++) { float L = k < 10 ? 2.6f * std::pow(.86f, k) : .95f * std::pow(.91f, k - 10); float a[3], c[3]; for (float& q : a) q = gs(S->rs); for (float& q : c) q = gs(S->rs); float n = std::sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); for (float& q : a) q *= 6.2831853f / (L * n);
    float v[3] = {a[1] * c[2] - a[2] * c[1], a[2] * c[0] - a[0] * c[2], a[0] * c[1] - a[1] * c[0]}; n = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); float A = std::pow(L, .34f) * .42f; for (int i = 0; i < 3; i++) { S->K[k][i] = a[i]; S->K[k][3 + i] = v[i] / n * A; } S->K[k][6] = rnd(S->rs) * 6.283f; S->K[k][7] = (1.0f + rnd(S->rs)) * 1.1f / L; }
  return S; }
void pl_free(void* h) { delete (Sys*)h; }
void pl_boxes(void* h, const float* b, int n) { Sys* S = (Sys*)h; S->b.resize(n); std::memcpy(S->b.data(), b, n * sizeof(Box)); }
void pl_wind(void* h, float x, float y, float z) { Sys* S = (Sys*)h; S->wind[0] = x; S->wind[1] = y; S->wind[2] = z; }
int pl_count(void* h) { return (int)((Sys*)h)->p.size(); }
// n sources: position(3) direction(3) carrier velocity(3) rate(puffs/s) speed spread r0 mass life
void pl_emit(void* h, const float* q, int n, float dt) {
  Sys* S = (Sys*)h;
  for (int i = 0; i < n; i++, q += 15) { float want = q[9] * dt; int c = (int)want + (rnd(S->rs) < want - (int)want); for (int k = 0; k < c; k++) { P p; float u = rnd(S->rs) * dt, sp = q[10] * (.85f + .3f * rnd(S->rs)); float d[3]; for (int j = 0; j < 3; j++) d[j] = q[3 + j] + gs(S->rs) * q[11]; float l = std::sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]); for (float& e : d) e /= l; p.vx = d[0] * sp + q[6]; p.vy = d[1] * sp + q[7]; p.vz = d[2] * sp + q[8]; float o = q[12] * .5f; p.x = q[0] + d[0] * sp * u - q[6] * u + gs(S->rs) * o; p.y = q[1] + d[1] * sp * u - q[7] * u + gs(S->rs) * o; p.z = q[2] + d[2] * sp * u - q[8] * u + gs(S->rs) * o; p.s = sp * u; p.age = u; p.r = q[12]; p.m = q[13] * (.6f + .8f * rnd(S->rs)); p.tau = q[14] * (.55f + .9f * rnd(S->rs)); p.wall = 0; S->p.push_back(p); } } }
void pl_step(void* h, float dt, float s0, float grow, float turb, float rise) {
  Sys* S = (Sys*)h; S->t += dt; size_t n = S->p.size(); P* p = S->p.data(); float t = S->t; const size_t B = 2048;
  dispatch_apply((n + B - 1) / B, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t c) { for (size_t i = c * B; i < std::min(n, (c + 1) * B); i++) { P& q = p[i]; float vx = q.vx - S->wind[0], vy = q.vy - S->wind[1], vz = q.vz - S->wind[2]; float v = std::sqrt(vx * vx + vy * vy + vz * vz) + 1e-6f; float k = 1 / (1 + dt * v / (q.s + s0)); float A = turb * (.16f * std::min(v, 9.f) + .30f + .25f * std::min(1.f, q.age)); float a = 0, b = 0, e = 0; for (int m = 0; m < 28; m++) { const float* w = S->K[m]; float f = std::sin(w[0] * q.x + w[1] * q.y + w[2] * q.z + w[6] + w[7] * t); a += w[3] * f; b += w[4] * f; e += w[5] * f; } if (q.z < .5f) e *= .35f + 1.3f * std::max(0.f, q.z);
      float hx = vx * k, hy = vy * k, hz = vz * k; q.vx = hx + S->wind[0]; q.vy = hy + S->wind[1]; q.vz = hz + S->wind[2] + rise * dt * std::min(1.f, q.age * 1.5f); float dx = (q.vx + a * A) * dt, dy = (q.vy + b * A) * dt, dz = (q.vz + e * A) * dt; q.x += dx; q.y += dy; q.z += dz; q.s += v * dt; q.age += dt; q.r += (grow * v * k + .11f * turb) * dt;
      if (q.z < .04f) { q.z = .04f + .02f * q.r; float w = -q.vz; if (w > .3f) { uint64_t s = (uint64_t)(i * 2654435761u) ^ (uint64_t)(q.age * 1e6f) ^ 0x5bd1e995u; for (int g = 0; g < 4; g++) rnd(s); float th = rnd(s) * 6.2831853f, c0 = .60f + .5f * rnd(s); q.vx = q.vx * .5f + std::cos(th) * w * c0; q.vy = q.vy * .5f + std::sin(th) * w * c0; q.vz = w * (.02f + .20f * rnd(s) * rnd(s)); q.wall = 1; } else q.vz = std::fabs(q.vz) * .3f; }
      for (const Box& o : S->b) { float ax = o.hx + .03f - std::fabs(q.x - o.cx), ay = o.hy + .03f - std::fabs(q.y - o.cy), az = o.hz + .03f - std::fabs(q.z - o.cz); if (ax > 0 && ay > 0 && az > 0) { float w; if (ax <= ay && ax <= az) { q.x += q.x > o.cx ? ax : -ax; w = std::fabs(q.vx); q.vx = 0; q.vz += w * .35f; q.vy += (q.y > o.cy ? .3f : -.3f) * w; } else if (ay <= az) { q.y += q.y > o.cy ? ay : -ay; w = std::fabs(q.vy); q.vy = 0; q.vz += w * .35f; } else { q.z += q.z > o.cz ? az : -az; w = std::fabs(q.vz); q.vz = 0; uint64_t s = (uint64_t)i * 7919u + 13; for (int g = 0; g < 4; g++) rnd(s); float th = rnd(s) * 6.283f; q.vx += std::cos(th) * w * .7f; q.vy += std::sin(th) * w * .7f; } } }
    } });
  S->p.erase(std::remove_if(S->p.begin(), S->p.end(), [](const P& q) { return q.age > q.tau * 3.2f; }), S->p.end()); }
// density grid nx*ny*nz (C order), origin o, voxel d. returns occupied bounds in bb
void pl_splat(void* h, float* g, const int* n, const float* o, float d, float rmax, int* bb) {
  Sys* S = (Sys*)h; const P* p = S->p.data(); size_t N = S->p.size(); int nx = n[0], ny = n[1], nz = n[2]; const int T = 48; std::vector<std::vector<uint32_t>> L(T); float w = nx / (float)T;
  for (size_t i = 0; i < N; i++) { float r = std::max(std::min(p[i].r, rmax), d * 1.05f) / d, x = (p[i].x - o[0]) / d; int a = std::max(0, (int)((x - r) / w)), b = std::min(T - 1, (int)((x + r) / w)); for (int k = a; k <= b; k++) L[k].push_back((uint32_t)i); }
  std::memset(g, 0, sizeof(float) * (size_t)nx * ny * nz); auto* LL = &L;
  dispatch_apply(T, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t c) { int x0 = (int)std::ceil(c * w), x1 = c == T - 1 ? nx : (int)std::ceil((c + 1) * w); for (uint32_t i : (*LL)[c]) { const P& q = p[i]; float R = std::max(std::min(q.r, rmax), d * 1.05f), r = R / d, X = (q.x - o[0]) / d - .5f, Y = (q.y - o[1]) / d - .5f, Z = (q.z - o[2]) / d - .5f; float fade = std::exp(-q.age / q.tau) * std::min(1.f, (3.2f - q.age / q.tau) * 1.2f); if (fade <= 0) continue; float m = q.m * fade / (R * R * R) * 1.5f; int a = std::max(x0, (int)std::ceil(X - r)), b = std::min(x1 - 1, (int)std::floor(X + r)), e = std::max(0, (int)std::ceil(Y - r)), f = std::min(ny - 1, (int)std::floor(Y + r)), u = std::max(0, (int)std::ceil(Z - r)), v = std::min(nz - 1, (int)std::floor(Z + r)); float ir = 1 / (r * r);
      for (int ix = a; ix <= b; ix++) { float dx = (ix - X); dx *= dx; for (int iy = e; iy <= f; iy++) { float dy = (iy - Y); dy = dy * dy + dx; if (dy >= r * r) continue; float* G = g + ((size_t)ix * ny + iy) * nz; for (int iz = u; iz <= v; iz++) { float dz = iz - Z; float k = 1 - (dy + dz * dz) * ir; G[iz] += k > 0 ? m * k * k : 0; } } } } });
  int lo[3] = {nx, ny, nz}, hi[3] = {0, 0, 0}; for (int x = 0; x < nx; x++) for (int y = 0; y < ny; y++) { const float* G = g + ((size_t)x * ny + y) * nz; for (int z = 0; z < nz; z++) if (G[z] > .02f) { lo[0] = std::min(lo[0], x); lo[1] = std::min(lo[1], y); lo[2] = std::min(lo[2], z); hi[0] = std::max(hi[0], x + 1); hi[1] = std::max(hi[1], y + 1); hi[2] = std::max(hi[2], z + 1); } } for (int i = 0; i < 3; i++) { bb[i] = lo[i]; bb[3 + i] = hi[i]; } }
}
