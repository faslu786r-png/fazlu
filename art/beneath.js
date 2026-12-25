/**
 * "2036, beneath the surface": a raw WebGL scene, ported from the design canvas.
 * A golden city floats on a calm sea; the camera sinks below the water to show
 * what it rests on, then rises again. Model and shaders match the design exactly.
 */
/** The model as interleaved position, normal, colour and material (10 floats per vertex). */
function buildModel() {
  const V = [];
  let seed = 7;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const pt = (p, n, c, m) => { V.push(p[0], p[1], p[2], n[0], n[1], n[2], c[0], c[1], c[2], m); };
  const tri = (a, b, c, col, m) => { const n = norm(cross(sub(b, a), sub(c, a))); pt(a, n, col, m); pt(b, n, col, m); pt(c, n, col, m); };
  const quad = (a, b, c, d, n, col, m) => { pt(a, n, col, m); pt(b, n, col, m); pt(c, n, col, m); pt(a, n, col, m); pt(c, n, col, m); pt(d, n, col, m); };
  const box = (x, y, z, w, h, d, col, m) => {
    const a = x - w / 2, b = x + w / 2, c = z - d / 2, e = z + d / 2, t = y + h;
    quad([a, y, e], [b, y, e], [b, t, e], [a, t, e], [0, 0, 1], col, m);
    quad([a, y, c], [b, y, c], [b, t, c], [a, t, c], [0, 0, -1], col, m);
    quad([a, y, c], [a, y, e], [a, t, e], [a, t, c], [-1, 0, 0], col, m);
    quad([b, y, c], [b, y, e], [b, t, e], [b, t, c], [1, 0, 0], col, m);
    quad([a, t, c], [b, t, c], [b, t, e], [a, t, e], [0, 1, 0], col, 0);
  };
  const lathe = (prof, seg, cx, cy, cz, col, m, wob) => {
    for (let i = 0; i < prof.length - 1; i++) {
      const p = prof[i], q = prof[i + 1];
      const sl = norm([p[1] - q[1], q[0] - p[0], 0]);
      for (let j = 0; j < seg; j++) {
        const at = (r, y, k) => { const a = k / seg * 6.28318; const w = wob ? 1 + wob * Math.sin(k * 2.4 + y * 1.7) * (k % seg === 0 ? 0 : 1) : 1; return [cx + Math.cos(a) * r * w, cy + y, cz + Math.sin(a) * r * w]; };
        const nn = (k) => { const a = k / seg * 6.28318; return [Math.cos(a) * sl[0], sl[1], Math.sin(a) * sl[0]]; };
        const A = at(p[0], p[1], j), B = at(p[0], p[1], j + 1), C = at(q[0], q[1], j + 1), D = at(q[0], q[1], j);
        if (wob) { const n = nn(j + 0.5); quad(A, B, C, D, n, col, m); }
        else { const n0 = nn(j), n1 = nn(j + 1); pt(A, n0, col, m); pt(B, n1, col, m); pt(C, n1, col, m); pt(A, n0, col, m); pt(C, n1, col, m); pt(D, n0, col, m); }
      }
    }
  };
  const ball = (x, y, z, r, col, m, st, sg) => {
    for (let i = 0; i < st; i++) for (let j = 0; j < sg; j++) {
      const at = (u, v) => { const a = u / st * 3.14159, b = v / sg * 6.28318; return [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)]; };
      const n = [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)];
      [0, 1, 2, 0, 2, 3].forEach((k) => pt([x + n[k][0] * r, y + n[k][1] * r, z + n[k][2] * r], n[k], col, m));
    }
  };
  const rod = (a, b, r0, r1, col, m) => {
    const d = norm(sub(b, a)); const s = norm(cross(d, Math.abs(d[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0])); const u = cross(d, s);
    for (let k = 0; k < 4; k++) {
      const dir = (q) => { const g = q * 1.5708; return [s[0] * Math.cos(g) + u[0] * Math.sin(g), s[1] * Math.cos(g) + u[1] * Math.sin(g), s[2] * Math.cos(g) + u[2] * Math.sin(g)]; };
      const p = dir(k), q = dir(k + 1), n = norm([p[0] + q[0], p[1] + q[1], p[2] + q[2]]);
      const mv = (o, v, r) => [o[0] + v[0] * r, o[1] + v[1] * r, o[2] + v[2] * r];
      quad(mv(a, p, r0), mv(a, q, r0), mv(b, q, r1), mv(b, p, r1), n, col, m);
    }
  };
  const person = (x, y, z, s, col) => {
    lathe([[0.2 * s, 0], [0.22 * s, 0.4 * s], [0.13 * s, 0.72 * s], [0, 0.76 * s]], 8, x, y, z, col, 0);
    ball(x, y + 0.92 * s, z, 0.16 * s, [0.42, 0.26, 0.18], 0, 5, 8);
  };

  // The floating city: disc, rock underside, towers, spire with its sun, halo ring
  const ivory = [0.96, 0.9, 0.8], gold = [0.95, 0.68, 0.3], glass = [0.38, 0.62, 0.72], rose = [0.9, 0.66, 0.58];
  lathe([[0, 0.3], [9.2, 0.3], [9.5, 0.12], [9.4, -0.1]], 64, 0, 0, 0, ivory, 0);
  lathe([[9.3, -0.1], [8.4, -0.9], [6.4, -2], [4.5, -3.2], [2.7, -4.7], [1.2, -6], [0, -7.2]], 22, 0, 0, 0, [0.52, 0.42, 0.38], 0, 0.07);
  let made = 0;
  const put = [];
  for (let i = 0; i < 900 && made < 92; i++) {
    const a = rnd() * 6.28318, r = 1.7 + rnd() * 6.1, x = Math.cos(a) * r, z = Math.sin(a) * r, w = 0.55 + rnd() * 0.55, d = 0.55 + rnd() * 0.55;
    if (put.some((p) => Math.abs(p[0] - x) < (p[2] + w) / 2 + 0.12 && Math.abs(p[1] - z) < (p[3] + d) / 2 + 0.12)) continue;
    put.push([x, z, w, d]); made++;
    const h = 1 + Math.pow(1 - r / 8.6, 1.4) * 10 * (0.55 + rnd() * 0.75) + rnd() * 0.9;
    const c = [ivory, ivory, gold, glass, rose][Math.floor(rnd() * 5)];
    box(x, 0.3, z, w, h, d, c, 1);
    const k = rnd();
    if (k < 0.35) ball(x, h + 0.35, z, Math.min(w, d) * 0.5, [0.3, 0.62, 0.42], 0, 5, 8);
    else if (k < 0.65) { box(x, h + 0.3, z, w * 0.6, h * 0.16, d * 0.6, c, 1); rod([x, h * 1.16 + 0.3, z], [x, h * 1.16 + 1.2, z], 0.03, 0.01, ivory, 0); }
    else if (k < 0.8) lathe([[Math.min(w, d) * 0.5, 0], [Math.min(w, d) * 0.3, 0.5], [0, 1]], 10, x, h + 0.3, z, gold, 0);
  }
  lathe([[1.15, 0.3], [0.75, 3], [0.5, 7], [0.36, 11], [0.6, 13.4], [0.9, 14.2], [0.3, 14.6], [0, 14.7]], 20, 0, 0, 0, ivory, 0);
  ball(0, 16.6, 0, 1.75, [1, 0.8, 0.42], 2, 16, 24);
  for (let i = 0; i < 72; i++) { const a = i / 72 * 6.28318, b = (i + 0.86) / 72 * 6.28318, R = 8.9; rod([Math.cos(a) * R, 7.4, Math.sin(a) * R], [Math.cos(b) * R, 7.4, Math.sin(b) * R], 0.11, 0.11, i % 6 ? ivory : [1, 0.75, 0.4], i % 6 ? 0 : 2); }

  // People on the rim; each holds a glowing screen with a red thread down to the eye
  const robes = [[0.93, 0.9, 0.84], [0.8, 0.35, 0.28], [0.25, 0.4, 0.6], [0.9, 0.7, 0.35], [0.3, 0.55, 0.45]];
  for (let i = 0; i < 44; i++) {
    const a = (i + rnd() * 0.5) / 44 * 6.28318, x = Math.cos(a) * 8.75, z = Math.sin(a) * 8.75;
    person(x, 0.3, z, 0.95 + rnd() * 0.25, robes[i % 5]);
    box(x * 1.035, 0.95, z * 1.035, 0.16, 0.22, 0.16, [0.6, 0.95, 1], 2);
    rod([x * 1.045, 0.3, z * 1.045], [0, -10.8, 0], 0.035, 0.035, [1, 0.22, 0.16], 4);
  }

  // Sea bed, drowned homes and palms
  const bed = [];
  for (let i = 0; i <= 14; i++) bed.push([i * i * 0.36, Math.sin(i * 1.3) * 0.22 * Math.min(i, 5) * 0.4]);
  lathe(bed.map((p) => [p[0], p[1]]).reverse(), 40, 0, -20, 0, [0.42, 0.44, 0.4], 0);
  for (let i = 0; i < 17; i++) {
    const a = i / 17 * 6.28318 + rnd() * 0.25, r = 4.6 + rnd() * 6.5, x = Math.cos(a) * r, z = Math.sin(a) * r, y = -20.5, w = 1.5 + rnd() * 0.8, d = 1.2 + rnd() * 0.5, h = 1.4 + rnd() * 0.4;
    box(x, y, z, w, h, d, [0.72, 0.68, 0.6], 0);
    const t = y + h, L = w / 2 + 0.25, D = d / 2 + 0.25, tile = [0.7, 0.3, 0.2];
    const p = [[x - L, t, z - D], [x + L, t, z - D], [x + L, t, z + D], [x - L, t, z + D]], q = [[x - L * 0.55, t + 0.85, z], [x + L * 0.55, t + 0.85, z]];
    tri(p[0], p[1], q[1], tile, 0); tri(p[0], q[1], q[0], tile, 0); tri(p[3], q[1], p[2], tile, 0); tri(p[3], q[0], q[1], tile, 0); tri(p[0], q[0], p[3], tile, 0); tri(p[1], p[2], q[1], tile, 0);
    const lit = i % 6 === 2 ? 2 : 0, wc = lit ? [1, 0.75, 0.35] : [0.08, 0.1, 0.12];
    box(x, y + 0.7, z, 0.34, 0.4, d + 0.06, wc, lit); box(x, y + 0.7, z, w + 0.06, 0.4, 0.34, wc, lit);
    if (i % 3 === 0) {
      const px = x + 1.7, pz = z + 0.6, top = [px + 0.5, -16.4, pz];
      rod([px, -20.4, pz], [px + 0.15, -18.4, pz], 0.12, 0.1, [0.4, 0.33, 0.26], 0); rod([px + 0.15, -18.4, pz], top, 0.1, 0.07, [0.4, 0.33, 0.26], 0);
      for (let k = 0; k < 7; k++) { const g = k / 7 * 6.28318, cx = Math.cos(g), cz = Math.sin(g); const m1 = [top[0] + cx * 0.8, top[1] + 0.2, top[2] + cz * 0.8], e = [top[0] + cx * 1.5, top[1] - 0.5, top[2] + cz * 1.5], s = [-cz * 0.2, 0, cx * 0.2]; tri(top, [m1[0] + s[0], m1[1], m1[2] + s[2]], [m1[0] - s[0], m1[1], m1[2] - s[2]], [0.24, 0.4, 0.33], 0); tri([m1[0] + s[0], m1[1], m1[2] + s[2]], e, [m1[0] - s[0], m1[1], m1[2] - s[2]], [0.24, 0.4, 0.33], 0); }
    }
  }
  // The glowing tree and the child who guards it
  rod([0, -20.1, 0], [0.08, -18.6, 0], 0.13, 0.07, [0.45, 0.35, 0.2], 0);
  rod([0.05, -18.9, 0], [0.6, -18.1, 0.2], 0.06, 0.03, [0.45, 0.35, 0.2], 0); rod([0.05, -19, 0], [-0.55, -18.2, -0.2], 0.06, 0.03, [0.45, 0.35, 0.2], 0);
  [[0.08, -17.9, 0, 0.62], [0.7, -17.95, 0.25, 0.42], [-0.62, -18.05, -0.25, 0.44], [0.1, -18, 0.6, 0.38], [0, -18.05, -0.62, 0.38]].forEach((b) => ball(b[0], b[1], b[2], b[3], [0.5, 1, 0.55], 2, 7, 10));
  person(1.5, -20.05, 0.9, 1.7, [1, 0.85, 0.5]);

  // The eye, positioned and turned in the vertex shader
  ball(0, 0, 0, 3, [0.93, 0.88, 0.8], 3, 30, 44);
  return { data: new Float32Array(V), count: V.length / 10 };
}

/** Falling sand, drifting lights above the city and specks in the water. */
function buildPoints() {
  const P = [];
  let s = 99; const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < 1500; i++) { const st = Math.floor(rnd() * 11) / 11 * 6.28318; P.push(st + rnd() * 0.07, 8.9 + rnd() * 0.45, rnd(), 0); }
  for (let i = 0; i < 150; i++) P.push(rnd() * 6.28318, 3 + rnd() * 9, rnd(), 1);
  for (let i = 0; i < 260; i++) P.push(rnd() * 6.28318, 3 + rnd() * 22, rnd(), 2);
  return new Float32Array(P);
}

/** Camera basis at loop position t (0 to 1), turned by the drag angle. */
function camera(t, yaw) {
  const ss = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
  const s = ss(0.34, 0.54, t) - ss(0.86, 1, t), mix = (a, b) => a + (b - a) * s;
  const a = t * 6.28318 + 0.6 + yaw, r = mix(42, 37), C = [Math.cos(a) * r, mix(13, -12), Math.sin(a) * r], T = [0, mix(5.6, -10.4), 0];
  let F = [T[0] - C[0], T[1] - C[1], T[2] - C[2]]; const l = Math.hypot(F[0], F[1], F[2]); F = F.map((v) => v / l);
  const h = Math.hypot(F[0], F[2]), R = [-F[2] / h, 0, F[0] / h];
  const U = [R[1] * F[2] - R[2] * F[1], R[2] * F[0] - R[0] * F[2], R[0] * F[1] - R[1] * F[0]];
  return { C: C, R: R, U: U, F: F, lid: ss(0.5, 0.6, t) - ss(0.86, 0.94, t), a: a };
}

function buildShaders() {
  const head = 'precision highp float;\nuniform vec3 uC,uR,uU,uF;uniform vec4 uP;uniform vec2 uE;uniform float uT,uLid;\n';
  const proj = 'vec4 proj(vec3 w){vec3 p=w-uC;vec3 v=vec3(dot(p,uR),dot(p,uU),dot(p,uF));return vec4(v.x*uP.x,v.y*uP.y,v.z*uP.z+uP.w,v.z);}\n';
  const sky = 'const vec3 S=vec3(.62,.12,-.775);\nvec3 sky(vec3 d){vec3 c=mix(vec3(1.,.66,.44),vec3(.62,.33,.5),smoothstep(0.,.12,d.y));c=mix(c,vec3(.07,.1,.25),smoothstep(.05,.33,d.y));float s=max(dot(d,S),0.);return c+vec3(1.,.6,.3)*(pow(s,12.)*.35+pow(s,300.)*.8);}\nvec3 deep(vec3 d){return mix(vec3(.008,.035,.06),vec3(.05,.27,.32),smoothstep(-.35,.5,d.y));}\n';
  return {
    bgV: 'attribute vec2 q;varying vec2 v;void main(){v=q;gl_Position=vec4(q,.9999,1.);}',
    bgF: head + sky + 'varying vec2 v;void main(){vec3 d=normalize(uF+uR*v.x/uP.x+uU*v.y/uP.y);float w=smoothstep(.4,-.4,uC.y);vec3 s=mix(sky(vec3(d.x,max(d.y,0.),d.z)),vec3(.03,.17,.23),1.-smoothstep(-.08,-.035,d.y));gl_FragColor=vec4(mix(s,deep(d),w),1.);}',
    obV: head + proj + 'attribute vec3 p,n,c;attribute float m;varying vec3 vp,vn,vl,vc;varying float vm;void main(){vec3 w=p,k=n;vl=n;if(m>2.5&&m<3.5){float a=uE.x;vec3 f=vec3(cos(a),0.,sin(a));vec3 r=vec3(-f.z,0.,f.x);w=r*p.x+vec3(0.,1.,0.)*p.y+f*p.z+vec3(0.,uE.y,0.);k=r*n.x+vec3(0.,1.,0.)*n.y+f*n.z;}vp=w;vn=k;vc=c;vm=m;gl_Position=proj(w);}',
    obF: head + sky + 'varying vec3 vp,vn,vl,vc;varying float vm;\nfloat h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}\nvoid main(){vec3 n=normalize(vn);vec3 v=normalize(uC-vp);float un=smoothstep(.1,-.5,vp.y);\nfloat df=max(dot(n,normalize(vec3(.62,.45,-.775))),0.);\nvec3 c=vc*(mix(vec3(.42,.4,.56),vec3(.17,.34,.4),un)+df*mix(vec3(.95,.66,.42),vec3(.14,.42,.48),un));\nvec3 e=vec3(0.,uE.y,0.)-vp;c+=un*vc*vec3(1.,.3,.16)*max(dot(n,normalize(e))*.7+.3,0.)*uLid*30./(14.+dot(e,e));\nvec3 g=vec3(0.,-17.6,0.)-vp;c+=un*vc*vec3(.45,1.,.5)*max(dot(n,normalize(g))*.6+.4,0.)*9./(3.+dot(g,g));\nif(vm>.5&&vm<1.5&&abs(n.y)<.5){float u=abs(n.x)>.5?vp.z:vp.x;vec2 q=vec2(u*4.2,vp.y*2.6);vec2 f=fract(q);float on=step(.28,f.x)*step(.34,f.y);float l=h(floor(q)+floor(n.xz*3.));c=mix(c,mix(vec3(.16,.2,.34),vec3(1.,.78,.42),step(.5,l)),on*.85);}\nelse if(vm>1.5&&vm<2.5){c=vc*(1.+.25*max(dot(n,v),0.));}\nelse if(vm>3.5){c=vc*(.45+.9*pow(.5+.5*sin(vp.y*1.6+uT*3.),4.));}\nelse if(vm>2.5){vec3 q=normalize(vl);float d=acos(clamp(q.z,-1.,1.));float a=atan(q.y,q.x);float fi=.5+.5*sin(a*46.+sin(d*30.)*1.5);\nvec3 w=c*1.25+vec3(.16,.08,.06);w=mix(w,vec3(.6,.1,.07),smoothstep(.8,1.,abs(sin(a*9.+d*7.+sin(d*13.)*.7)))*smoothstep(.75,1.25,d)*.6);\nvec3 ir=mix(vec3(1.,.62,.16),vec3(.72,.09,.04),smoothstep(.26,.7,d))*(.6+.6*fi);w=mix(ir,w,smoothstep(.68,.73,d));w=mix(vec3(.01),w,smoothstep(.27,.31,d));w+=vec3(1.)*smoothstep(.13,.08,length(q.xy-vec2(.2,.24)))*step(0.,q.z);\nfloat li=uLid*.78*sqrt(max(1.-q.x*q.x*1.05,0.))-.015;float ld=smoothstep(li-.02,li+.02,abs(q.y));vec3 sk=vec3(.3,.2,.19)*(.5+.6*max(dot(n,v),0.))*(1.-.45*smoothstep(.1,0.,abs(abs(q.y)-li-.08)));if(q.z<-.1)ld=1.;c=mix(w,sk,ld);}\nfloat ds=length(uC-vp);float cw=smoothstep(.4,-.4,uC.y);\nc=mix(c,vec3(.03,.17,.23),(1.-cw)*un*(1.-exp(min(vp.y,0.)*.05)));\nc=mix(c,mix(vec3(.008,.035,.06),vec3(.05,.27,.32),smoothstep(-.35,.5,-v.y)),cw*(1.-exp(-ds*.005-pow(ds*.0165,4.))));\ngl_FragColor=vec4(c,1.);}',
    waV: head + proj + 'attribute vec2 q;varying vec3 vp;void main(){vp=vec3(q.x*420.,0.,q.y*420.);gl_Position=proj(vp);}',
    waF: head + sky + 'varying vec3 vp;void main(){vec2 p=vp.xz;float ds=length(vp-uC);float k=1./(1.+ds*.012);vec3 n=normalize(vec3((sin(p.x*1.1+uT*.9)+sin(p.y*.8-uT*1.1)+.6*sin((p.x+p.y)*1.9+uT*1.6))*k,17.,(cos(p.y*1.2+uT)+cos(p.x*.7-uT*.8)+.6*cos((p.x-p.y)*1.7+uT*1.4))*k));vec3 d=normalize(vp-uC);float f=pow(1.-abs(dot(d,n)),3.);vec3 r=reflect(d,n);r.y=abs(r.y);\nfloat up=step(0.,uC.y);vec3 c=mix(vec3(.03,.17,.23),sky(r),.12+.75*f);c+=vec3(1.,.7,.4)*pow(max(dot(r,S),0.),90.)*.7;\nfloat a=mix(.7,.96,f);vec3 lo=mix(vec3(.12,.45,.48),vec3(.9,.75,.55),pow(1.-f,4.)*.4)+vec3(.35)*pow(max(n.x*8.+.2,0.),3.);c=mix(lo,c,up);a=mix(mix(.3,.75,f),a,up);\nfloat fa=smoothstep(mix(45.,90.,up),mix(230.,380.,up),ds);c=mix(c,mix(deep(d),sky(vec3(d.x,0.,d.z)),up),fa);a=mix(a,1.,fa);gl_FragColor=vec4(c,a);}',
    ptV: head + proj + 'attribute vec4 q;uniform float uS;varying vec4 vc;void main(){vec3 w;float s=.07;float k=q.z;if(q.w<.5){float f=fract(k+uT*.035*(.8+k*.4));float r=q.y+f*.5;w=vec3(cos(q.x)*r,.2-f*20.2,sin(q.x)*r);w.x+=sin(uT*.7+k*40.)*.08;vc=vec4(1.,.76,.36,.85);}else if(q.w<1.5){float a=q.x+uT*(.05+.08*k);w=vec3(cos(a)*q.y,2.+k*15.+sin(uT+k*20.)*.4,sin(a)*q.y);s=.1;vc=vec4(1.,.92,.72,.9);}else{w=vec3(cos(q.x)*q.y,-19.5+mod(k*19.+uT*.25,19.),sin(q.x)*q.y);s=.06;vc=vec4(.6,.9,.9,.4);}gl_Position=proj(w);gl_PointSize=max(1.5,s*uS/gl_Position.w);}',
    ptF: 'precision highp float;varying vec4 vc;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vc.rgb,vc.a*smoothstep(.5,.2,d));}'
  };
}

/** Start the scene. Throws if WebGL is unavailable; returns a function that stops it. */
export function startBeneathScene({ canvas, above, below, seconds = 36 }) {
  const gl = canvas.getContext('webgl', { antialias: true, alpha: false });
  if (!gl) throw new Error('WebGL is not available in this browser.');

  const program = (v, f) => {
    const p = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      gl.attachShader(p, s);
      gl.deleteShader(s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`Shader failed: ${gl.getProgramInfoLog(p)}`);
    return p;
  };
  const buffer = (data) => {
    const b = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    return b;
  };
  const sh = buildShaders();
  const pBg = program(sh.bgV, sh.bgF), pOb = program(sh.obV, sh.obF), pWa = program(sh.waV, sh.waF), pPt = program(sh.ptV, sh.ptF);
  const model = buildModel(), pts = buildPoints();
  const bOb = buffer(model.data), bPt = buffer(pts), bQuad = buffer(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]));

  let time = 0, yaw = 0;
  const draw = () => {
    const W = canvas.width, H = canvas.height, k = camera((time / seconds) % 1, yaw);
    const fy = 1 / Math.tan(0.436), fx = fy * H / W, n = 0.3, f = 700;
    const set = (p) => {
      gl.useProgram(p); const u = (s) => gl.getUniformLocation(p, s);
      gl.uniform3fv(u('uC'), k.C); gl.uniform3fv(u('uR'), k.R); gl.uniform3fv(u('uU'), k.U); gl.uniform3fv(u('uF'), k.F);
      gl.uniform4f(u('uP'), fx, fy, (f + n) / (f - n), -2 * f * n / (f - n)); gl.uniform2f(u('uE'), k.a + Math.sin(time * 0.5) * 0.12, -10.8);
      gl.uniform1f(u('uT'), time); gl.uniform1f(u('uLid'), k.lid); gl.uniform1f(u('uS'), H * fy / 2);
    };
    const at = (p, s, c, st, o) => { const l = gl.getAttribLocation(p, s); if (l < 0) return; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, gl.FLOAT, false, st * 4, o * 4); };
    gl.viewport(0, 0, W, H); gl.depthMask(true); gl.clearColor(0.06, 0.14, 0.22, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    set(pBg); gl.bindBuffer(gl.ARRAY_BUFFER, bQuad); at(pBg, 'q', 2, 2, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.enable(gl.DEPTH_TEST);
    set(pOb); gl.bindBuffer(gl.ARRAY_BUFFER, bOb); at(pOb, 'p', 3, 10, 0); at(pOb, 'n', 3, 10, 3); at(pOb, 'c', 3, 10, 6); at(pOb, 'm', 1, 10, 9); gl.drawArrays(gl.TRIANGLES, 0, model.count);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    const water = () => { set(pWa); gl.bindBuffer(gl.ARRAY_BUFFER, bQuad); at(pWa, 'q', 2, 2, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
    const dust = () => { set(pPt); gl.bindBuffer(gl.ARRAY_BUFFER, bPt); at(pPt, 'q', 4, 4, 0); gl.drawArrays(gl.POINTS, 0, pts.length / 4); };
    if (k.C[1] > 0) { dust(); water(); } else { water(); dust(); }
    gl.depthMask(true);
    const w = Math.min(1, Math.max(0, (1.5 - k.C[1]) / 5));
    above.style.opacity = String(Math.max(0, 1 - w * 2));
    below.style.opacity = String(Math.max(0, w * 2 - 1));
  };

  // Play only while on screen; with Reduce Motion on, hold one frame under the water.
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let raf = 0, last = 0, visible = true;
  const loop = (now) => {
    if (last) time += Math.min(0.1, (now - last) / 1000);
    last = now;
    draw();
    raf = requestAnimationFrame(loop);
  };
  const sync = () => {
    cancelAnimationFrame(raf);
    last = 0;
    if (reduceMotion.matches) {
      time = 0.66 * seconds;
      draw();
    } else if (visible) {
      raf = requestAnimationFrame(loop);
    }
  };
  const watcher = new IntersectionObserver((entries) => {
    visible = entries[entries.length - 1].isIntersecting;
    sync();
  });

  // Drag to turn
  let dragX = null;
  const down = (e) => {
    dragX = e.clientX;
    canvas.setPointerCapture(e.pointerId);
  };
  const move = (e) => {
    if (dragX === null) return;
    yaw += (e.clientX - dragX) * 0.006;
    dragX = e.clientX;
    if (reduceMotion.matches) draw();
  };
  const up = () => {
    dragX = null;
  };
  canvas.addEventListener('pointerdown', down);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  reduceMotion.addEventListener('change', sync);
  watcher.observe(canvas);
  sync();

  return () => {
    cancelAnimationFrame(raf);
    watcher.disconnect();
    reduceMotion.removeEventListener('change', sync);
    canvas.removeEventListener('pointerdown', down);
    canvas.removeEventListener('pointermove', move);
    canvas.removeEventListener('pointerup', up);
    canvas.removeEventListener('pointercancel', up);
    [bOb, bPt, bQuad].forEach((b) => gl.deleteBuffer(b));
    [pBg, pOb, pWa, pPt].forEach((p) => gl.deleteProgram(p));
  };
}
