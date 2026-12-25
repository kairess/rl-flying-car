// flysim — batched rigid-body simulator for a cold-gas-thruster car.
// World: metres, z up. Body frame: x forward, y left, z up, origin at the centre of gravity.
// One env = one car. Cars never collide with each other (they are "ghosts" sharing one world).
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <random>
#include <algorithm>
#include <dispatch/dispatch.h>

typedef double D;
struct V3 { D x, y, z; };
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 operator*(V3 a, D s) { return {a.x * s, a.y * s, a.z * s}; }
static inline D dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline D len(V3 a) { return std::sqrt(dot(a, a)); }
static inline D clampd(D v, D lo, D hi) { return v < lo ? lo : (v > hi ? hi : v); }
struct Q { D w, x, y, z; };
static inline Q qmul(Q a, Q b) {
  return {a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z, a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
          a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w};
}
static inline Q qconj(Q q) { return {q.w, -q.x, -q.y, -q.z}; }
static inline Q qnorm(Q q) { D n = 1 / std::sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z); return {q.w * n, q.x * n, q.y * n, q.z * n}; }
struct M3 { V3 c0, c1, c2; };  // columns = body axes in world
static inline M3 qmat(Q q) {
  D x = q.x, y = q.y, z = q.z, w = q.w;
  return {{1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)},
          {2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)},
          {2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)}};
}
static inline V3 mul(const M3& m, V3 v) { return m.c0 * v.x + m.c1 * v.y + m.c2 * v.z; }
static inline V3 tmul(const M3& m, V3 v) { return {dot(m.c0, v), dot(m.c1, v), dot(m.c2, v)}; }

// ---------------------------------------------------------------- car constants
static const D G = 9.81, DRY = 1700, FUEL0 = 300, ISP = 55;
static const D WHEEL_R = 0.355;
static const int NT = 10, NA = 12;  // 10 nozzles + wheel drive + suction fans
struct Thr { V3 p, d; D f; };
static const Thr THR[NT] = {
    // four rear nozzles, 80 kN together (published figure)
    {{-1.80, 0.37, 0.03}, {1, 0, 0}, 20000}, {{-1.80, 0.125, 0.03}, {1, 0, 0}, 20000},
    {{-1.80, -0.125, 0.03}, {1, 0, 0}, 20000}, {{-1.80, -0.37, 0.03}, {1, 0, 0}, 20000},
    // four corner nozzles firing down behind each wheel (12 kN each is our assumption)
    {{1.20, 0.82, -0.22}, {0, 0, 1}, 12000}, {{1.20, -0.82, -0.22}, {0, 0, 1}, 12000},
    {{-1.62, 0.82, -0.22}, {0, 0, 1}, 12000}, {{-1.62, -0.82, -0.22}, {0, 0, 1}, 12000},
    // two front side nozzles for yaw
    {{2.15, 0.80, -0.08}, {0, -1, 0}, 5000}, {{2.15, -0.80, -0.08}, {0, 1, 0}, 5000}};
static const V3 WHEEL[4] = {{1.695, 0.83, -0.125}, {1.695, -0.83, -0.125}, {-1.13, 0.83, -0.125}, {-1.13, -0.83, -0.125}};
static const D FAN_F = 46000;  // 4,700 kgf of suction (published figure)

#ifdef DENSE
static const D PT = 0.30;
#else
static const D PT = 1.0;
#endif
struct BP { V3 p; };
static std::vector<V3> makeBody() {
  // hull stations: x, half-width low, half-width beltline, z floor, z belt, z roof, half-width roof
  std::vector<V3> v;
  D st[][7] = {{2.50, .62, .66, -.27, .02, .05, .50}, {2.05, .94, .96, -.31, .10, .20, .70}, {1.45, .97, 1.0, -.31, .28, .34, .70},
               {0.75, .97, 1.0, -.31, .32, .55, .62}, {0.05, .97, 1.0, -.31, .34, .73, .56}, {-0.65, .97, 1.0, -.31, .37, .73, .54},
               {-1.25, .97, 1.0, -.31, .40, .62, .55}, {-1.86, .90, .98, -.18, .42, .46, .80}};
  for (auto& s : st)
    for (int sg = -1; sg <= 1; sg += 2) {
      v.push_back({s[0], sg * s[1], s[3]});
      v.push_back({s[0], sg * s[2], s[4]});
      v.push_back({s[0], sg * s[6], s[5]});
    }
#ifdef DENSE  // replay build: the whole skin collides, so nothing can sink into a wall between two points
  v.clear(); const int NX = 34, NE = 7;
  for (int i = 0; i < NX; i++) {
    D x = -1.86 + 4.36 * i / (NX - 1), q[6]; int k = 0; while (k < 6 && x < st[k + 1][0]) k++;
    D u = (st[k][0] - x) / (st[k][0] - st[k + 1][0]); for (int j = 0; j < 6; j++) q[j] = st[k][j + 1] + (st[k + 1][j + 1] - st[k][j + 1]) * u;
    D ring[6][2] = {{-q[0], q[2]}, {q[0], q[2]}, {q[1], q[3]}, {q[5], q[4]}, {-q[5], q[4]}, {-q[1], q[3]}};
    for (int e = 0; e < 6; e++) for (int j = 0; j < NE; j++) { D f = (D)j / NE; auto a = ring[e], b = ring[(e + 1) % 6]; v.push_back({x, a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f}); }
  }
#endif
  for (int i = 0; i < 4; i++)  // tyre outer faces, so wheels collide with walls
    for (int sg = -1; sg <= 1; sg += 2) v.push_back({WHEEL[i].x + sg * 0.25, WHEEL[i].y > 0 ? 0.98 : -0.98, -0.17});
  return v;
}
static const std::vector<V3> BODY = makeBody();

// ---------------------------------------------------------------- world
struct Box { V3 c, h; M3 R; };
struct Wall { V3 c; M3 R; D ht; std::vector<D> py, pz; D hw, hh; };  // slab, normal = local x, polygon hole
struct Ramp { bool on = false; D x0, R, th, L, hw, tk; };
struct Pool { bool on = false; D x0, x1, y0, y1, depth, level; };
enum { G_PASS = 0, G_HOLD = 1, G_LAND = 2 };
struct Gate { int type; V3 p; Q q; M3 R; D tol, hold, vdes, watt; };
struct World {
  std::vector<Box> boxes; std::vector<Wall> walls; Ramp ramp; Pool pool; std::vector<Gate> gates;
  V3 start{0, 0, 0}, startJit{0, 0, 0}; Q startQ{1, 0, 0, 0}; D startYawJit = 0;
  D bx0 = -80, bx1 = 80, by = 40, bz = 40; int fan = 0; D maxT = 8; int drive = 1;
};

struct Hit { D d; V3 n; };
static inline void consider(Hit& h, D d, V3 n) { if (d < h.d) { h.d = d; h.n = n; } }

static void sdBox(const Box& b, V3 p, Hit& h) {
  V3 l = tmul(b.R, p - b.c);
  V3 q{std::fabs(l.x) - b.h.x, std::fabs(l.y) - b.h.y, std::fabs(l.z) - b.h.z};
  if (q.x > h.d || q.y > h.d || q.z > h.d) return;
  V3 s{l.x < 0 ? -1.0 : 1.0, l.y < 0 ? -1.0 : 1.0, l.z < 0 ? -1.0 : 1.0};
  if (q.x < 0 && q.y < 0 && q.z < 0) {
    if (q.x > q.y && q.x > q.z) consider(h, q.x, b.R.c0 * s.x);
    else if (q.y > q.z) consider(h, q.y, b.R.c1 * s.y);
    else consider(h, q.z, b.R.c2 * s.z);
  } else {
    V3 o{std::max(q.x, 0.0), std::max(q.y, 0.0), std::max(q.z, 0.0)};
    D d = len(o); if (d < h.d) { V3 n = mul(b.R, {o.x * s.x / d, o.y * s.y / d, o.z * s.z / d}); consider(h, d, n); }
  }
}
// signed distance to polygon (negative inside) + outward direction
static D sdPoly(const std::vector<D>& py, const std::vector<D>& pz, D y, D z, D& ny, D& nz) {
  size_t n = py.size(); D best = 1e18, by = 0, bz = 0; bool in = false;
  for (size_t i = 0, j = n - 1; i < n; j = i++) {
    D ey = py[j] - py[i], ez = pz[j] - pz[i], wy = y - py[i], wz = z - pz[i];
    D t = clampd((wy * ey + wz * ez) / (ey * ey + ez * ez), 0, 1); D cy = wy - ey * t, cz = wz - ez * t; D d = cy * cy + cz * cz;
    if (d < best) { best = d; by = cy; bz = cz; }
    if ((pz[i] > z) != (pz[j] > z) && y < (py[j] - py[i]) * (z - pz[i]) / (pz[j] - pz[i]) + py[i]) in = !in;
  }
  D d = std::sqrt(best) + 1e-12; D s = in ? -1 : 1; ny = s * by / d; nz = s * bz / d; return s * d;
}
static void sdWall(const Wall& w, V3 p, Hit& h) {
  V3 l = tmul(w.R, p - w.c); D dx = std::fabs(l.x) - w.ht; if (dx > h.d) return;
  if (std::fabs(l.y) > w.hw + h.d || std::fabs(l.z) > w.hh + h.d) return;
  D ny, nz; D dp = sdPoly(w.py, w.pz, l.y, l.z, ny, nz);  // <0 inside the hole
  D dout = std::max(std::fabs(l.y) - w.hw, std::fabs(l.z) - w.hh);
  D sx = l.x < 0 ? -1 : 1;
  D dhole = -dp;  // solid where dhole<0
  if (dhole > 0) {  // in hole tube (or its extension)
    D ox = std::max(dx, 0.0); D d = std::sqrt(ox * ox + dhole * dhole);
    if (d < h.d) { V3 n = mul(w.R, {ox * sx / d, -ny * dhole / d, -nz * dhole / d}); consider(h, d, n); }
    return;
  }
  D din = std::max(dx, std::max(dout, dhole));
  if (din <= 0) {
    if (dx >= dhole && dx >= dout) consider(h, dx, w.R.c0 * sx);
    else if (dhole >= dout) consider(h, dhole, mul(w.R, {0, -ny, -nz}));
    else { if (std::fabs(l.y) - w.hw > std::fabs(l.z) - w.hh) consider(h, dout, w.R.c1 * (l.y < 0 ? -1.0 : 1.0)); else consider(h, dout, w.R.c2 * (l.z < 0 ? -1.0 : 1.0)); }
  } else if (dout <= 0) consider(h, dx, w.R.c0 * sx);
  else { D ox = std::max(dx, 0.0); D oy = std::max(std::fabs(l.y) - w.hw, 0.0), oz = std::max(std::fabs(l.z) - w.hh, 0.0); D d = std::sqrt(ox * ox + oy * oy + oz * oz) + 1e-9;
    consider(h, d, mul(w.R, {ox * sx / d, oy * (l.y < 0 ? -1 : 1) / d, oz * (l.z < 0 ? -1 : 1) / d})); }
}
static void sdRamp(const Ramp& r, V3 p, Hit& h) {
  D ay = std::fabs(p.y); if (ay > r.hw + 0.2) return;
  D dx = p.x - r.x0, dz = p.z - r.R; D rad = std::sqrt(dx * dx + dz * dz) + 1e-9;
  D th = std::atan2(dx, -dz); if (th < -0.6) th += 2 * M_PI;  // 0 at bottom, grows forward/up
  D d; V3 n;
  if (th >= 0 && th <= r.th) { d = r.R - rad; n = {-dx / rad, 0, -dz / rad}; }
  else {
    D ct = std::cos(r.th), st = std::sin(r.th); D px = p.x - (r.x0 + r.R * st), pz = p.z - (r.R - r.R * ct);
    D s = px * ct + pz * st; if (s < 0 || s > r.L) return; n = {-st, 0, ct}; d = px * n.x + pz * n.z;
  }
  if (d < -r.tk - 0.15) return;
  if (d < -r.tk * 0.6) { d = -(d + r.tk); if (d > h.d) return; consider(h, d, n * -1.0); return; }
  if (d < h.d) consider(h, d, n);
}
static Hit worldSD(const World& w, V3 p) {
  Hit h{1e3, {0, 0, 1}};
  const Pool& P = w.pool;
  if (P.on && p.x > P.x0 && p.x < P.x1 && p.y > P.y0 && p.y < P.y1) {
    consider(h, p.z + P.depth, {0, 0, 1});
    if (p.z < 0) { consider(h, p.x - P.x0, {1, 0, 0}); consider(h, P.x1 - p.x, {-1, 0, 0}); consider(h, p.y - P.y0, {0, 1, 0}); consider(h, P.y1 - p.y, {0, -1, 0}); }
  } else consider(h, p.z, {0, 0, 1});
  if (w.ramp.on) sdRamp(w.ramp, p, h);
  for (auto& b : w.boxes) sdBox(b, p, h);
  for (auto& a : w.walls) sdWall(a, p, h);
  return h;
}

// ---------------------------------------------------------------- car state
struct Car {
  V3 p, v, w; Q q; D fuel, thr[NT], cmd[NA], spin[4], comp[4], fan, wet;
  int gate, wheels; D hold, t, landT; bool dead, done, success; D prevDist, prevAtt; D act[NA], pact[NA]; D peakHit; int deadStep;
  D passQ;  // quality of last gate
  D flood; V3 off;
};
struct Env { World w; std::vector<Car> c; std::vector<std::mt19937> rng; int n; D rc[16]; std::vector<V3> goff, soff; };

static const D DT = 1.0 / 240;
static const int SUB = 8;  // 30 Hz control

static void reset1(Env& e, int i) {
  Car& c = e.c[i]; auto& r = e.rng[i]; std::uniform_real_distribution<D> U(-1, 1);
  std::memset(&c, 0, sizeof(Car));
  c.off = e.goff[i]; c.p = e.w.start + e.soff[i] + V3{U(r) * e.w.startJit.x, U(r) * e.w.startJit.y, U(r) * e.w.startJit.z}; c.p.z += 0.36;
  D yaw = U(r) * e.w.startYawJit; c.q = qmul(e.w.startQ, {std::cos(yaw / 2), 0, 0, std::sin(yaw / 2)});
  c.fuel = FUEL0; c.deadStep = -1;
  if (!e.w.gates.empty()) { c.prevDist = len(e.w.gates[0].p + c.off - c.p); c.prevAtt = 0; }
}

static void substep(const World& w, Car& c, bool& crash) {
  M3 R = qmat(c.q); D m = DRY + c.fuel; D ms = m / 2000.0;
  D Ix = 640 * ms, Iy = 2650 * ms, Iz = 2850 * ms;
  V3 F{0, 0, -m * G}, T{0, 0, 0};  // F world, T body
  D used = 0;
  for (int k = 0; k < NT; k++) {
    D target = c.fuel > 0 ? c.cmd[k] : 0; D tau = target > c.thr[k] ? 0.050 : 0.035;
    c.thr[k] += (target - c.thr[k]) * (DT / tau); if (c.thr[k] < 1e-4) c.thr[k] = 0;
    D press = clampd(c.fuel / 25.0, 0, 1); D f = c.thr[k] * THR[k].f * press; if (f <= 0) continue;
    V3 fb = THR[k].d * f; F = F + mul(R, fb); T = T + cross(THR[k].p, fb); used += f;
  }
  c.fuel = std::max(0.0, c.fuel - used / (ISP * G) * DT);
  // aerodynamic drag in body axes
  V3 vb = tmul(R, c.v); D sp = len(c.v);
  V3 fd{-0.6 * 0.60 * sp * vb.x, -0.6 * 3.2 * sp * vb.y, -0.6 * 7.0 * sp * vb.z}; F = F + mul(R, fd);
  T = T - V3{c.w.x * 160, c.w.y * 420, c.w.z * 420};
  // suction fans: only work when the floor is close to, and parallel with, a surface
  c.fan += ((w.fan ? c.cmd[11] : 0) - c.fan) * (DT / 0.12);
  if (w.fan && c.fan > 0.01) {
    Hit h = worldSD(w, c.p - R.c2 * 0.30); D al = dot(h.n, R.c2);
    if (h.d < 0.35 && al > 0.85) { D g = clampd(1 - (h.d - 0.14) / 0.21, 0, 1); F = F - h.n * (FAN_F * c.fan * g); }
  }
  // wheels: sprung contact along the surface normal
  c.wheels = 0; D drive = w.drive ? c.cmd[10] : 0;
  for (int k = 0; k < 4; k++) {
    V3 r = mul(R, WHEEL[k]), pw = c.p + r; Hit h = worldSD(w, pw); D pen = WHEEL_R - h.d; D al = dot(h.n, R.c2);
    if (pen <= 0 || al < 0.55) { c.comp[k] += (-0.05 - c.comp[k]) * 0.05; c.spin[k] *= 0.999; continue; }
    V3 vc = c.v + mul(R, cross(c.w, WHEEL[k])) + cross(mul(R, c.w), h.n * -WHEEL_R); D vn = dot(vc, h.n);
    D fn = 82000 * pen - 5200 * vn; if (pen > 0.13) fn += 500000 * (pen - 0.13); if (fn < 0) fn = 0; if (fn > 160000) fn = 160000;
    V3 fx = R.c0 - h.n * dot(R.c0, h.n); D fl = len(fx) + 1e-9; fx = fx * (1 / fl); V3 fy = cross(h.n, fx);
    D vx = dot(vc, fx), vy = dot(vc, fy), mu = 1.15;
    D flon = -60 * vx, flat = -9000 * vy;
    if (c.done && c.success) flon = -7000 * vx; else flon += drive >= 0 ? drive * 6500 * clampd(1 - vx / 95, 0, 1) : drive * 9000 * clampd(vx * 2, -1, 1);
    if (c.t < 0.05 || (w.drive == 0)) flon = -7000 * vx;
    D ft = std::sqrt(flon * flon + flat * flat), lim = mu * fn; if (ft > lim) { flon *= lim / ft; flat *= lim / ft; }
    V3 f = h.n * fn + fx * flon + fy * flat; F = F + f; T = T + tmul(R, cross(r - h.n * (WHEEL_R - pen), f));
    c.comp[k] = pen; c.spin[k] = vx / WHEEL_R; c.wheels++;
  }
  // body contacts
  D bounding = 2.9; Hit hb = worldSD(w, c.p);
  bool pool = w.pool.on && c.p.x > w.pool.x0 - 3 && c.p.x < w.pool.x1 + 3 && c.p.z < w.pool.level + 3;
  if (hb.d < bounding || pool) {
    int sub = 0;
    for (const V3& b : BODY) {
      V3 r = mul(R, b), pp = c.p + r; Hit h = worldSD(w, pp); V3 vc = c.v + mul(R, cross(c.w, b));
      if (h.d < 0) {
        D vn = dot(vc, h.n); D hitv = -vn; if (hitv > c.peakHit) c.peakHit = hitv;
        bool belly = dot(h.n, R.c2) > 0.85; if (hitv > (belly ? 4.5 : 1.6) || h.d < (belly ? -0.25 : -0.10)) crash = true;
        D fn = PT * (420000 * -h.d - 5500 * vn); fn = clampd(fn, 0, 260000);
        V3 vt = vc - h.n * vn; D st = len(vt); D ff = std::min(0.45 * fn, PT * 9000 * st); V3 f = h.n * fn; if (st > 1e-6) f = f - vt * (ff / st);
        F = F + f; T = T + tmul(R, cross(r, f));
      }
      if (pool && pp.x > w.pool.x0 && pp.x < w.pool.x1 && pp.z < w.pool.level) {
        sub++; D dep = clampd((w.pool.level - pp.z) / 0.35, 0, 1); D nb = (D)BODY.size();
        D fl = clampd((c.flood - 0.42) / 0.36, 0, 1); fl = fl * fl * (3 - 2 * fl); D buoy = 3700.0 * G / nb * dep * (1 - 0.70 * fl);   // sealed cabin: floats high, then fills
        D sv = len(vc);
        V3 f = V3{0, 0, buoy} - vc * ((900 * sv + 1500) / nb * dep * 3.0); F = F + f; T = T + tmul(R, cross(r, f));
      }
    }
    if (sub > 6 * (int)BODY.size() / 56) { crash = true; c.wet = std::min(1.0, c.wet + DT * 4); c.flood = std::min(1.0, c.flood + DT * 0.22); for (int k = 0; k < NT; k++) c.cmd[k] = 0; }
  }
  c.v = c.v + F * (DT / m);
  V3 Iw{Ix * c.w.x, Iy * c.w.y, Iz * c.w.z}; V3 tq = T - cross(c.w, Iw);
  c.w = c.w + V3{tq.x / Ix, tq.y / Iy, tq.z / Iz} * DT; D wl = len(c.w); if (wl > 25) c.w = c.w * (25 / wl);
  D vl = len(c.v); if (vl > 120) c.v = c.v * (120 / vl);
  c.p = c.p + c.v * DT;
  D a = len(c.w) * DT; Q dq{1, 0, 0, 0}; if (a > 1e-9) { V3 ax = c.w * (std::sin(a / 2) / (a / DT)); dq = {std::cos(a / 2), ax.x, ax.y, ax.z}; }
  c.q = qnorm(qmul(c.q, dq)); c.t += DT;
}

static D attErr(Q a, Q b) { Q d = qmul(qconj(a), b); D w = std::min(1.0, std::fabs(d.w)); return 2 * std::acos(w); }

static const int NOBS = 62;
static void observe(const Env& e, const Car& c, float* o) {
  int k = 0; M3 R = qmat(c.q); auto put = [&](D v) { o[k++] = (float)clampd(v, -6, 6); };
  auto sq = [](D v, D s) { return v / s; };
  const auto& gs = e.w.gates; int gi = std::min(c.gate, (int)gs.size() - 1); const Gate& g = gs[gi]; const Gate& g2 = gs[std::min(gi + 1, (int)gs.size() - 1)];
  V3 d = g.p + c.off - c.p; V3 db = tmul(R, d); V3 dg = tmul(g.R, d); D dl = len(d) + 1e-6;
  put(sq(db.x, 10)); put(sq(db.y, 10)); put(sq(db.z, 10)); put(db.x / dl); put(db.y / dl); put(db.z / dl);
  put(dg.x / 3); put(dg.y / 1.5); put(dg.z / 1.5);
  V3 a0 = tmul(R, g.R.c0), a2 = tmul(R, g.R.c2); put(a0.x); put(a0.y); put(a0.z); put(a2.x); put(a2.y); put(a2.z);
  V3 d2 = tmul(R, g2.p + c.off - c.p); put(d2.x / 15); put(d2.y / 15); put(d2.z / 15);
  V3 b0 = tmul(R, g2.R.c0), b2 = tmul(R, g2.R.c2); put(b0.x); put(b0.y); put(b0.z); put(b2.x); put(b2.y); put(b2.z);
  V3 up = tmul(R, {0, 0, 1}); put(up.x); put(up.y); put(up.z);
  V3 vb = tmul(R, c.v); put(vb.x / 10); put(vb.y / 5); put(vb.z / 5); V3 vg = tmul(g.R, c.v); put(vg.x / 10); put(vg.y / 5); put(vg.z / 5);
  put(c.w.x / 4); put(c.w.y / 3); put(c.w.z / 3);
  for (int i = 0; i < NT; i++) put(c.thr[i]);
  put(c.fuel / FUEL0); put(c.p.z / 5 - 1); put(std::min(worldSD(e.w, c.p).d, 6.0) / 2 - 1);
  for (int i = 0; i < 4; i++) put(c.comp[i] > 0 ? 1 : 0);
  put(g.type == G_PASS); put(g.type == G_HOLD); put(g.type == G_LAND); put(c.hold); put(c.fan); put(g.vdes / 10);
  put((D)gi / 4.0);
  while (k < NOBS) o[k++] = 0;
}

// one 30 Hz control step for one car; returns reward
static float control(Env& e, int i, const float* act, float* rec, int recEvery) {
  Car& c = e.c[i]; const World& w = e.w; bool was = c.dead || c.done;
  for (int k = 0; k < NA; k++) { c.pact[k] = c.act[k]; c.act[k] = clampd(act[k], -1.5, 1.5); }
  for (int k = 0; k < 4; k++) c.cmd[k] = clampd(c.act[k] * 0.8 - 0.10, 0, 1);
  for (int k = 4; k < 8; k++) c.cmd[k] = clampd(c.act[k] * 0.6 + 0.40, 0, 1);
  for (int k = 8; k < 10; k++) c.cmd[k] = clampd(c.act[k], 0, 1);
  c.cmd[10] = clampd(c.act[10], -1, 1); c.cmd[11] = clampd(0.5 + c.act[11], 0, 1);
  if (c.done && c.success) { for (int k = 0; k < NA; k++) c.cmd[k] = 0; c.cmd[11] = 0; }
  bool crash = false; int ro = 0;
  for (int s = 0; s < SUB; s++) {
    substep(w, c, crash);
    if (rec && (s + 1) % recEvery == 0) {
      float* o = rec + (ro++) * 32; o[0] = c.p.x; o[1] = c.p.y; o[2] = c.p.z; o[3] = c.q.w; o[4] = c.q.x; o[5] = c.q.y; o[6] = c.q.z;
      D pr = clampd(c.fuel / 25.0, 0, 1); for (int k = 0; k < NT; k++) o[7 + k] = c.thr[k] * pr; for (int k = 0; k < 4; k++) o[17 + k] = c.comp[k]; for (int k = 0; k < 4; k++) o[21 + k] = c.spin[k];
      o[25] = c.fuel; o[26] = c.fan; o[27] = c.gate; o[28] = c.dead ? 1 : (c.success ? 2 : 0); o[29] = c.peakHit; o[30] = c.wet; o[31] = len(c.v);
    }
  }
  D* K = e.rc; D rw = 0;
  if (was) return 0;
  const Gate& g = w.gates[c.gate]; M3 R = qmat(c.q); V3 d = g.p + c.off - c.p; D dist = len(d); D ae = attErr(c.q, g.q);
  D close = std::exp(-dist / g.watt);
  // progress potential
  rw += (g.type == G_LAND ? K[15] : K[0]) * (c.prevDist - dist); c.prevDist = dist;  // no progress pay while landing: it taught the cars to ram the landing zone
  D att = -ae * close; rw += K[1] * (att - c.prevAtt) + K[2] * att * 0.033; c.prevAtt = att;
  rw -= K[3] * (c.w.x * c.w.x * 0.25 + c.w.y * c.w.y + c.w.z * c.w.z) * 0.033 * (g.type == G_PASS ? 0.25 : 1.0);
  D da = 0, us = 0; for (int k = 0; k < NA; k++) { D q = c.act[k] - c.pact[k]; da += q * q; } for (int k = 0; k < NT; k++) us += c.cmd[k] * THR[k].f;
  rw -= K[4] * da; rw -= K[5] * us / 48000 * 0.033;
  bool adv = false;
  if (g.type != G_LAND && !w.fan && c.wheels >= 1 && c.t > 0.3) rw -= 2.5 * 0.033;  // any wheel on the ground is not flying (was >= 3: the AI learned to stand on two wheels)
  if (g.type == G_PASS) {
    V3 l = tmul(g.R, c.p - g.p - c.off); D lat = std::sqrt(l.y * l.y + l.z * l.z);
    if (l.x > 0) {
      if (lat < g.tol * 3 && (K[14] <= 0 || ae < K[14])) { c.passQ = std::exp(-(lat * lat) / (g.tol * g.tol)) * std::exp(-(ae * ae) / 0.35); rw += K[6] * (K[13] + (1 - K[13]) * c.passQ); adv = true; }
      else { crash = true; }
    }
    if (g.vdes > 0) { D q = dot(c.v, g.R.c0) / g.vdes - 1; rw -= K[7] * (q > 0 ? 0.55 * clampd(q - 0.15, 0, 1) : 0.10 * clampd(-q - 0.2, 0, 1)); }  // too fast costs more than too slow
  } else if (g.type == G_HOLD) {
    // follow a velocity field that slows down towards the target
    D sp = std::min(g.tol > 0.7 ? 14.0 : 7.0, 1.7 * dist); V3 vr = d * (sp / (dist + 1e-6)); V3 ev = c.v - vr; D e2 = dot(ev, ev);
    rw += K[8] * 0.033 * (0.45 * std::exp(-e2 / 12.0) + 0.55 * std::exp(-dist * dist / 0.8) * std::exp(-dot(c.v, c.v) / 3.0)) * std::exp(-ae * ae / 0.5);
    if (dist < g.tol && ae < 0.35) c.hold += (1.0 / 30) / g.hold; if (c.hold >= 1) { rw += K[6]; adv = true; }
  } else {
    // glide-slope: approach, flare, touch down gently, then brake
    D hgt = std::max(0.0, c.p.z - g.p.z - c.off.z); D lat = std::hypot(d.x, d.y); D vh = std::min(20.0, std::min(1.3 * lat, std::sqrt(13.0 * lat))); D hd = g.tol > 20 ? 0.0 : std::min(6.0, 0.45 * std::max(0.0, lat - 0.5 * g.tol));  // long runway: just come down
    D vzr = clampd(1.6 * (hd - hgt), -(0.5 + 1.1 * hgt), 4.0); if (hgt < 0.03) vzr = std::min(vzr, 0.0);
    V3 vr{d.x / (lat + 1e-6) * vh, d.y / (lat + 1e-6) * vh, vzr}; V3 ev = c.v - vr; D eh = ev.x * ev.x + ev.y * ev.y, ez = ev.z * ev.z;
    // separate terms: a horizontal speed error must not hide the vertical (flare) signal
    rw += K[9] * 0.033 * (0.28 * std::exp(-ez / 5.0) + 0.14 * std::exp(-ez / 40.0) + 0.16 * std::exp(-eh / 20.0) + 0.16 * std::exp(-eh / 250.0) + 0.26 * std::exp(-ae * ae / 0.4));
    if (c.wheels == 0) rw -= K[12];  // optional: hanging in the air above the runway does not pay
    if (c.wheels == 4 && lat < g.tol && len(c.v) < 0.8 && ae < 0.3) c.landT += 1.0 / 30; else c.landT = 0;
    if (c.landT > 0.3) { rw += K[10] * (0.4 + 0.6 * std::exp(-lat * lat / (g.tol * g.tol * 0.25))); c.done = true; c.success = true; }
  }
  if (adv) { c.gate++; c.hold = 0; if (c.gate >= (int)w.gates.size()) { c.gate = (int)w.gates.size() - 1; c.done = true; c.success = true; }
    const Gate& ng = w.gates[c.gate]; c.prevDist = len(ng.p + c.off - c.p); c.prevAtt = -attErr(c.q, ng.q) * std::exp(-c.prevDist / ng.watt); }
  if (c.p.x < w.bx0 || c.p.x > w.bx1 || std::fabs(c.p.y) > w.by || c.p.z > w.bz) crash = true;
  // parked or lying upside down on the floor
  if (R.c2.z < -0.3 && c.p.z < 0.9 && len(c.v) < 1.0) crash = true;
  if (crash && !c.done) { c.dead = true; rw -= K[11] + 0.25 * std::min(15.0, std::max(c.peakHit, 0.3 * len(c.v))); }
  return (float)rw;
}

extern "C" {
void* fs_create(int n, int seed) { Env* e = new Env(); e->n = n; e->c.resize(n); e->goff.assign(n, {0, 0, 0}); e->soff.assign(n, {0, 0, 0}); for (int i = 0; i < n; i++) e->rng.emplace_back(seed * 100003 + i * 7919 + 17);
  D k[16] = {1.0, 1.5, 0.6, 0.02, 0.004, 0.05, 8, 1, 3.0, 5.0, 35, 6, 0, 0.25, 0, 0}; std::memcpy(e->rc, k, sizeof k); return e; }
void fs_free(void* h) { delete (Env*)h; }
void fs_rc(void* h, int i, double v) { ((Env*)h)->rc[i] = v; }
static M3 ypr(double yaw, double pitch, double roll, Q& q) { Q a{std::cos(yaw / 2), 0, 0, std::sin(yaw / 2)}, b{std::cos(pitch / 2), 0, std::sin(pitch / 2), 0}, c{std::cos(roll / 2), std::sin(roll / 2), 0, 0}; q = qmul(qmul(a, b), c); return qmat(q); }
void fs_start(void* h, const double* p, const double* jit, double yaw, double yawJit) { World& w = ((Env*)h)->w; w.start = {p[0], p[1], p[2]}; w.startJit = {jit[0], jit[1], jit[2]}; ypr(yaw, 0, 0, w.startQ); w.startYawJit = yawJit; }
void fs_bounds(void* h, double x0, double x1, double y, double z, int fan, int drive) { World& w = ((Env*)h)->w; w.bx0 = x0; w.bx1 = x1; w.by = y; w.bz = z; w.fan = fan; w.drive = drive; }
void fs_box(void* h, const double* c, const double* hs, double yaw) { Box b; b.c = {c[0], c[1], c[2]}; b.h = {hs[0], hs[1], hs[2]}; Q q; b.R = ypr(yaw, 0, 0, q); ((Env*)h)->w.boxes.push_back(b); }
void fs_wall(void* h, const double* c, double yaw, double ht, double hw, double hh, const double* py, const double* pz, int n) { Wall a; a.c = {c[0], c[1], c[2]}; Q q; a.R = ypr(yaw, 0, 0, q); a.ht = ht; a.hw = hw; a.hh = hh; a.py.assign(py, py + n); a.pz.assign(pz, pz + n); ((Env*)h)->w.walls.push_back(a); }
void fs_ramp(void* h, double x0, double R, double th, double L, double hw, double tk) { Ramp& r = ((Env*)h)->w.ramp; r = {true, x0, R, th, L, hw, tk}; }
void fs_pool(void* h, double x0, double x1, double y0, double y1, double depth, double level) { ((Env*)h)->w.pool = {true, x0, x1, y0, y1, depth, level}; }
// type, xyz, yaw,pitch,roll, tol, hold, vdes, watt
void fs_gate(void* h, const double* g) { Gate a; a.type = (int)g[0]; a.p = {g[1], g[2], g[3]}; a.R = ypr(g[4], g[5], g[6], a.q); a.tol = g[7]; a.hold = g[8]; a.vdes = g[9]; a.watt = g[10]; ((Env*)h)->w.gates.push_back(a); }
void fs_offsets(void* h, int i, const double* g, const double* s) { Env* e = (Env*)h; e->goff[i] = {g[0], g[1], g[2]}; e->soff[i] = {s[0], s[1], s[2]}; }
int fs_nobs() { return NOBS; } int fs_nact() { return NA; }
void fs_reset(void* h, float* obs) { Env* e = (Env*)h; dispatch_apply(e->n, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t i) { reset1(*e, (int)i); observe(*e, e->c[i], obs + i * NOBS); }); }
// status: 0 alive, 1 dead, 2 success.  rec: [n][SUB/recEvery][32] or null
void fs_step(void* h, const float* act, float* obs, float* rew, int32_t* status, float* rec, int recEvery) {
  Env* e = (Env*)h; int per = rec ? SUB / recEvery : 0; int CH = 16; int nb = (e->n + CH - 1) / CH;
  dispatch_apply(nb, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t b) { for (int i = (int)b * CH; i < std::min(e->n, (int)(b + 1) * CH); i++) {
    rew[i] = control(*e, i, act + i * NA, rec ? rec + (size_t)i * per * 32 : nullptr, recEvery); observe(*e, e->c[i], obs + i * NOBS);
    status[i] = e->c[i].dead ? 1 : (e->c[i].done ? 2 : 0); } });
}
void fs_info(void* h, float* out) { Env* e = (Env*)h; for (int i = 0; i < e->n; i++) { Car& c = e->c[i]; float* o = out + i * 8; o[0] = c.p.x; o[1] = c.p.y; o[2] = c.p.z; o[3] = c.gate; o[4] = c.fuel; o[5] = c.peakHit; o[6] = c.passQ; o[7] = c.t; } }
void fs_setstate(void* h, int i, const double* s) { Car& c = ((Env*)h)->c[i]; c.p = {s[0], s[1], s[2]}; c.q = qnorm({s[3], s[4], s[5], s[6]}); c.v = {s[7], s[8], s[9]}; c.w = {s[10], s[11], s[12]}; c.fuel = s[13]; }
void fs_sdf(void* h, const double* p, int n, double* out) { Env* e = (Env*)h; for (int i = 0; i < n; i++) out[i] = worldSD(e->w, {p[i * 3], p[i * 3 + 1], p[i * 3 + 2]}).d; }
}
