// The phone screens of Day One, episode 1: our own flat 2D UIs (every app and company name is made up). Each fills a
// 516 x 868 screen, in px at 1080; t = seconds since the overlay came up, dur = how long it stays. Every number that
// carries the story is large (>= 50 px), every line of text >= 24 px, and each screen settles early enough to be read
// twice. The screen contents have defaults (overlays.ts), so { type: "dana_text" } alone is a complete screen.
import React from "react";
import { count, easeInOut, easeOut, money, Msg, ramp, Screen } from "./overlays";

export const SW = 516, SH = 868;

type P<T extends Screen["type"]> = { s: Extract<Screen, { type: T }>; t: number; dur: number };

const AVATARS = ["#e8735a", "#5aa9a0", "#8f7ad1", "#d9a13b", "#5b8dd9", "#c96590", "#6fae5a"];

const Avatar: React.FC<{ name: string; size: number; i?: number }> = ({ name, size, i }) => (
  <div style={{
    width: size, height: size, borderRadius: size, flex: "none", display: "flex", alignItems: "center", justifyContent: "center",
    background: AVATARS[(i ?? name.charCodeAt(0)) % AVATARS.length], color: "#ffffff", fontWeight: 900, fontSize: size * 0.5,
  }}>{name[0]}</div>
);

/** slides an element up into place from time `at` */
const appear = (t: number, at: number, dy = 26): React.CSSProperties => {
  const k = easeOut(ramp(t, at, at + 0.28));
  return { opacity: k, transform: `translateY(${(1 - k) * dy}px)` };
};

export const StatusBar: React.FC<{ color: string }> = ({ color }) => (
  <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 46, zIndex: 3 }}>
    <div style={{ position: "absolute", left: SW / 2 - 70, top: 12, width: 140, height: 28, borderRadius: 16, background: "#0c0a12" }} />
    <svg width="84" height="20" viewBox="0 0 84 20" style={{ position: "absolute", right: 34, top: 16 }} fill={color}>
      {[0, 1, 2, 3].map((i) => <rect key={i} x={i * 8} y={13 - i * 3.6} width="5" height={5 + i * 3.6} rx="1" />)}
      <rect x="46" y="3" width="32" height="15" rx="4" fill="none" stroke={color} strokeWidth="2" />
      <rect x="49" y="6" width="19" height="9" rx="2" />
      <rect x="80" y="7" width="3" height="7" rx="1" />
    </svg>
  </div>
);

// ---------------------------------------------------------------- text threads (dark)
const DANA: Msg[] = [
  { text: "The room is ready. The 30th?", mine: false },
  { text: "Nine more days.", mine: true },
  { text: "I'll keep the porch light on.", mine: false },
];
const RAY: Msg[] = [
  { text: "Frankie!! Lucky's tonight?", mine: false },
  { text: "You still owe me. $380.", mine: false },
  { text: "Pick up, buddy.", mine: false },
];

const Thread: React.FC<{ contact: string; messages: Msg[]; stamp: string; t: number; dur: number }> = ({ contact, messages, stamp, t, dur }) => {
  const step = Math.min(2.4, (dur * 0.62) / Math.max(1, messages.length));
  const at = (i: number) => 0.7 + i * step;
  return (
    <div style={{ background: "#15121c", height: SH, color: "#f6f1fb" }}>
      <div style={{ height: 170, background: "#221d2d", padding: "58px 26px 0", display: "flex", alignItems: "center", gap: 18, boxSizing: "border-box" }}>
        <svg width="22" height="36" viewBox="0 0 22 36"><path d="M19 3 L4 18 L19 33" stroke="#7aa7ff" strokeWidth="6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
        <Avatar name={contact} size={70} />
        <div style={{ fontSize: 42, fontWeight: 900 }}>{contact}</div>
      </div>
      <div style={{ textAlign: "center", fontSize: 24, fontWeight: 800, color: "#8c83a0", paddingTop: 22 }}>{stamp}</div>
      <div style={{ padding: "24px 26px", display: "flex", flexDirection: "column", gap: 22 }}>
        {messages.map((m, i) => {
          const typing = !m.mine && t >= at(i) - 0.5 && t < at(i);
          if (t < at(i) && !typing) return null;
          return (
            <div key={i} style={{
              alignSelf: m.mine ? "flex-end" : "flex-start", maxWidth: 410, borderRadius: 34, padding: typing ? "22px 30px" : "20px 28px",
              background: m.mine ? "#3b6df0" : "#332d42", fontSize: 38, fontWeight: 800, lineHeight: 1.25,
              ...(typing ? {} : appear(t, at(i), 18)),
            }}>
              {typing
                ? <span style={{ display: "flex", gap: 10 }}>{[0, 1, 2].map((d) => <span key={d} style={{ width: 16, height: 16, borderRadius: 16, background: "#b9b0cc", opacity: 0.4 + 0.6 * Math.max(0, Math.sin(t * 9 - d)) }} />)}</span>
                : m.text}
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- the clinic (light)
const Clinic: React.FC<P<"clinic_appt">> = ({ s, t }) => {
  const when = s.when ?? "Today, 2:15 PM";
  const visit = s.visit ?? "First visit: withdrawal care";
  const note = s.note ?? "Please do not stop drinking on your own. Your nurse will call you every day.";
  const pop = easeOut(ramp(t, 0.15, 0.55));
  return (
    <div style={{ background: "#eef6f5", height: SH, color: "#17323a" }}>
      <div style={{ height: 132, background: "#1d7f86", padding: "54px 28px 0", display: "flex", alignItems: "center", gap: 16, boxSizing: "border-box" }}>
        <svg width="54" height="54" viewBox="0 0 54 54"><circle cx="27" cy="27" r="25" fill="#ffffff" /><path d="M22 12h10v10h10v10H32v10H22V32H12V22h10z" fill="#1d7f86" /></svg>
        <div style={{ color: "#ffffff", fontSize: 30, fontWeight: 900, lineHeight: 1.1 }}>Millbrook<br />Community Clinic</div>
      </div>
      <div style={{ textAlign: "center", padding: "22px 24px 0" }}>
        <svg width="92" height="92" viewBox="0 0 104 104" style={{ transform: `scale(${0.5 + 0.5 * pop})`, opacity: pop }}>
          <circle cx="52" cy="52" r="48" fill="#2fb36d" />
          <path d="M30 54 L46 70 L76 36" stroke="#ffffff" strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <div style={{ fontSize: 38, fontWeight: 900, marginTop: 10, ...appear(t, 0.3) }}>Appointment confirmed</div>
      </div>
      <div style={{ margin: "20px 26px 0", background: "#ffffff", borderRadius: 28, padding: "20px 30px", boxShadow: "0 8px 26px rgba(20,60,70,0.12)", ...appear(t, 0.6) }}>
        <div style={{ fontSize: 24, fontWeight: 800, color: "#5d7b82" }}>WHEN</div>
        <div style={{ fontSize: 46, fontWeight: 900, lineHeight: 1.05, color: "#1d7f86", whiteSpace: "nowrap" }}>{when}</div>
        <div style={{ fontSize: 24, fontWeight: 800, color: "#5d7b82", marginTop: 14 }}>VISIT</div>
        <div style={{ fontSize: 32, fontWeight: 900, lineHeight: 1.12 }}>{visit}</div>
        <div style={{ fontSize: 24, fontWeight: 800, color: "#5d7b82", marginTop: 14 }}>WHERE</div>
        <div style={{ fontSize: 30, fontWeight: 800 }}>14 Elm Street, Millbrook</div>
      </div>
      <div style={{ margin: "18px 26px 0", background: "#fff3d6", borderRadius: 24, padding: "14px 24px", fontSize: 26, fontWeight: 800, lineHeight: 1.25, color: "#6e4a00", ...appear(t, 1.1) }}>{note}</div>
    </div>
  );
};

// ---------------------------------------------------------------- the bank (light)
const BankHeader: React.FC<{ name: string }> = ({ name }) => (
  <div style={{ height: 150, background: "#143a63", padding: "62px 30px 0", display: "flex", alignItems: "center", gap: 16, boxSizing: "border-box" }}>
    <svg width="54" height="54" viewBox="0 0 54 54">
      <circle cx="27" cy="27" r="25" fill="#ffffff" />
      <path d="M12 40 H42 M15 40 V24 M24 40 V24 M30 40 V24 M39 40 V24 M10 22 L27 11 L44 22 Z" stroke="#143a63" strokeWidth="3.5" fill="#143a63" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
    <div style={{ color: "#ffffff", fontSize: 38, fontWeight: 900 }}>{name}</div>
  </div>
);

const BankBalance: React.FC<P<"bank_balance">> = ({ s, t }) => {
  const balance = s.balance ?? 11.4, loan = s.loan ?? 4200, due = s.due ?? "Due by the 30th";
  const k = easeOut(ramp(t, 1.3, 1.6));
  return (
    <div style={{ background: "#f4f6f9", height: SH, color: "#1b2433" }}>
      <BankHeader name="Millbrook Savings" />
      <div style={{ margin: "26px 26px 0", background: "#ffffff", borderRadius: 30, padding: "26px 34px 30px", boxShadow: "0 8px 26px rgba(20,40,70,0.12)" }}>
        <div style={{ fontSize: 32, fontWeight: 900 }}>F. Hale</div>
        <div style={{ fontSize: 26, fontWeight: 700, color: "#6b7689" }}>Checking balance</div>
        <div style={{ fontSize: 96, fontWeight: 900, marginTop: 8, fontVariantNumeric: "tabular-nums" }}>{money(balance)}</div>
        <div style={{ display: "inline-block", marginTop: 6, padding: "8px 22px", borderRadius: 30, background: "#fde8c8", color: "#8a4b00", fontSize: 28, fontWeight: 900, ...appear(t, 0.6) }}>Low balance</div>
      </div>
      <div style={{ margin: "26px 26px 0", background: "#fff1ef", border: "4px solid #d9483b", borderRadius: 30, padding: "24px 34px 28px", position: "relative", ...appear(t, 1.0) }}>
        <div style={{ fontSize: 28, fontWeight: 900, color: "#8a1f16" }}>Hale Auto loan</div>
        <div style={{ fontSize: 26, fontWeight: 800, color: "#8a1f16", opacity: 0.8 }}>Past due</div>
        <div style={{ fontSize: 80, fontWeight: 900, color: "#c4281b", fontVariantNumeric: "tabular-nums", lineHeight: 1.1 }}>{money(loan)}</div>
        <div style={{ fontSize: 31, fontWeight: 900, color: "#8a1f16" }}>{due}</div>
        <div style={{ position: "absolute", right: 20, top: 38, border: "5px solid #c4281b", color: "#c4281b", borderRadius: 12, padding: "0 12px", fontSize: 28, fontWeight: 900, transform: `rotate(8deg) scale(${1.6 - 0.6 * k})`, opacity: 0.9 * k }}>PAST DUE</div>
      </div>
    </div>
  );
};

const BalanceRoll: React.FC<P<"balance_roll">> = ({ s, t, dur }) => {
  const from = s.from ?? 71.4, to = s.to ?? 1271.4;
  const at = Math.min(0.9, dur * 0.2);
  const k = easeInOut(ramp(t, at + 0.2, at + 0.2 + Math.min(2.2, dur * 0.45)));
  const value = from + (to - from) * k;
  return (
    <div style={{ background: "#f4f6f9", height: SH, color: "#1b2433" }}>
      <BankHeader name="Millbrook Savings" />
      <div style={{ margin: "34px 26px 0", background: "#ffffff", borderRadius: 30, padding: "30px 34px 36px", boxShadow: "0 8px 26px rgba(20,40,70,0.12)" }}>
        <div style={{ fontSize: 32, fontWeight: 900 }}>F. Hale</div>
        <div style={{ fontSize: 26, fontWeight: 700, color: "#6b7689" }}>Checking balance</div>
        <div style={{ fontSize: 86, fontWeight: 900, marginTop: 12, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap", color: k > 0.02 ? "#12884f" : "#1b2433" }}>{money(value)}</div>
        <div style={{ display: "inline-block", marginTop: 10, padding: "8px 22px", borderRadius: 30, background: "#dcf3e6", color: "#0f6e40", fontSize: 32, fontWeight: 900, ...appear(t, at + 0.2) }}>{`+${money(to - from)}`}</div>
      </div>
      <div style={{ margin: "30px 26px 0", ...appear(t, at) }}>
        <div style={{ fontSize: 26, fontWeight: 800, color: "#6b7689", padding: "0 10px 12px" }}>Incoming</div>
        <div style={{ background: "#ffffff", borderRadius: 26, padding: "20px 18px", display: "flex", alignItems: "center", gap: 12, boxShadow: "0 8px 26px rgba(20,40,70,0.12)" }}>
          <Avatar name={s.credit?.from ?? "Hale Auto bookings"} size={54} i={3} />
          <div style={{ lineHeight: 1.2, whiteSpace: "nowrap" }}>
            <div style={{ fontSize: 28, fontWeight: 900 }}>{s.credit?.from ?? "12 deposits"}</div>
            <div style={{ fontSize: 24, fontWeight: 700, color: "#6b7689" }}>{s.credit?.memo ?? "Bookings"}</div>
          </div>
          <div style={{ marginLeft: "auto", fontSize: 32, fontWeight: 900, color: "#12884f", whiteSpace: "nowrap" }}>{`+${money(s.credit?.amount ?? to - from)}`}</div>
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- Millbrook Neighbors (made-up neighbourhood app)
const GREEN = "#2f7d57";
const NeighborsHeader: React.FC<{ sub?: string }> = ({ sub }) => (
  <div style={{ height: 134, background: GREEN, padding: "58px 28px 0", display: "flex", alignItems: "center", gap: 14, boxSizing: "border-box" }}>
    <svg width="48" height="48" viewBox="0 0 48 48">
      <circle cx="24" cy="24" r="23" fill="#ffffff" />
      <path d="M9 34 L24 14 L39 34 Z" fill={GREEN} /><rect x="20" y="26" width="8" height="12" fill="#ffffff" />
      <circle cx="35" cy="14" r="5" fill="#f2b630" />
    </svg>
    <div style={{ color: "#ffffff", fontSize: 31, fontWeight: 900, lineHeight: 1.05 }}>Millbrook<br />Neighbors</div>
    {sub && <div style={{ marginLeft: "auto", color: "#cfeadc", fontSize: 24, fontWeight: 800 }}>{sub}</div>}
  </div>
);

const Heart: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 32 32">
    <path d="M16 29 C6 22 2 16.5 2 11 C2 6 5.6 3 9.4 3 C12.4 3 14.8 4.8 16 7.2 C17.2 4.8 19.6 3 22.6 3 C26.4 3 30 6 30 11 C30 16.5 26 22 16 29 Z" fill="#e8465c" />
  </svg>
);

/** the garage with its sign lit and the tow truck out front */
const GarageShot: React.FC<{ w: number; h: number }> = ({ w, h }) => (
  <svg width={w} height={h} viewBox="0 0 516 250" preserveAspectRatio="xMidYMid slice">
    <rect width="516" height="250" fill="#ffd9a8" />
    <rect y="190" width="516" height="60" fill="#8d8f9a" />
    <rect y="186" width="516" height="8" fill="#b9bbc4" />
    <g stroke="#241326" strokeWidth="5" strokeLinejoin="round" strokeLinecap="round">
      <path d="M60 190 V74 L258 36 L456 74 V190 Z" fill="#e5b98a" />
      <rect x="112" y="106" width="292" height="84" fill="#3b2f4a" />
      <path d="M112 106 H404 M112 124 H404" stroke="#6a5a80" strokeWidth="4" fill="none" />
      <rect x="150" y="14" width="216" height="42" rx="8" fill="#2a2233" />
      <rect x="62" y="150" width="20" height="40" fill="#c8582b" />
      {/* tow truck */}
      <path d="M196 196 V158 H250 L268 134 H318 L332 158 H388 V196 Z" fill="#d9483b" />
      <path d="M272 140 H314 L324 158 H266 Z" fill="#bfe3f4" />
      <path d="M330 152 L430 98" stroke="#2a2233" strokeWidth="7" fill="none" />
      <circle cx="238" cy="198" r="19" fill="#2a2233" /><circle cx="356" cy="198" r="19" fill="#2a2233" />
      <circle cx="238" cy="198" r="7" fill="#c9c9d2" strokeWidth="3" /><circle cx="356" cy="198" r="7" fill="#c9c9d2" strokeWidth="3" />
    </g>
    <text x="258" y="46" textAnchor="middle" fontSize="30" fontWeight="900" fill="#ffd34d" fontFamily="NunitoCast" letterSpacing="3">HALE AUTO</text>
    <circle cx="258" cy="36" r="150" fill="#ffd34d" opacity="0.08" />
  </svg>
);

const NAMES = ["Priya N.", "Tom B.", "Grace L.", "Marco D.", "Ivy S.", "Hank W.", "Rosa M.", "Felix K.", "June P.", "Omar A.", "Bea C.", "Nils R."];
const COMMENTS = ["Wait. Hale's is open again?", "Same Frank?? No way.", "Booked a brake check!", "Saved my Saturday. Thank you!"];

const NeighborsPost: React.FC<P<"neighbors_post">> = ({ s, t, dur }) => {
  const caption = s.caption ?? "Hale's is open. Fixed my car in ten minutes.";
  const lk = s.likes ?? { from: 3, to: 148 };
  const comments = s.comments ?? COMMENTS;
  const likes = lk.from + (lk.to - lk.from) * easeInOut(ramp(t, 0.5, Math.min(3, dur * 0.55)));
  const cc = (s.commentCount ?? 40) * easeInOut(ramp(t, 0.9, Math.min(3.4, dur * 0.6)));
  const first = dur * 0.25, step = Math.min(1.0, (dur * 0.45) / Math.max(1, comments.length));
  return (
    <div style={{ background: "#f7f3ea", height: SH, color: "#2a2620" }}>
      <NeighborsHeader />
      <div style={{ display: "flex", alignItems: "center", gap: 14, padding: "14px 24px 6px" }}>
        <Avatar name="Gloria" size={56} i={0} />
        <div>
          <div style={{ fontSize: 30, fontWeight: 900, lineHeight: 1.1 }}>Gloria</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: "#7d7466" }}>Gloria's Diner · just now</div>
        </div>
      </div>
      <div style={{ padding: "0 24px 10px", fontSize: 27, fontWeight: 800, lineHeight: 1.22 }}>{caption}</div>
      <GarageShot w={SW} h={240} />
      <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 24px", borderBottom: "2px solid #e3dccb" }}>
        <Heart size={44} />
        <div style={{ fontSize: 56, fontWeight: 900, fontVariantNumeric: "tabular-nums" }}>{count(likes)}</div>
        <div style={{ fontSize: 26, fontWeight: 800, color: "#7d7466" }}>likes</div>
        <div style={{ marginLeft: "auto", fontSize: 28, fontWeight: 900, color: "#2f7d57", fontVariantNumeric: "tabular-nums" }}>{`${Math.round(cc)} comments`}</div>
      </div>
      <div style={{ padding: "2px 24px" }}>
        {comments.slice(0, 3).map((c, i) => (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 10, ...appear(t, first + i * step) }}>
            <Avatar name={NAMES[(i * 3) % NAMES.length]} size={42} i={i + 2} />
            <div style={{ lineHeight: 1.12 }}>
              <div style={{ fontSize: 20, fontWeight: 800, color: "#7d7466" }}>{NAMES[(i * 3) % NAMES.length]}</div>
              <div style={{ fontSize: 26, fontWeight: 800 }}>{c}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- booking requests (dark)
const JOBS = ["Brake check, Sat", "Oil change, Fri", "Tire swap, Sat", "Won't start, Mon", "Check engine light", "Battery, Sun", "Brake check, Tue", "Oil change, Sat", "Tune-up, Fri", "AC repair, Sun", "Tire swap, Mon", "Strange noise, Sat"];

const Bookings: React.FC<P<"bookings">> = ({ s, t, dur }) => {
  const total = s.count ?? 12, deposit = s.deposit ?? 100;
  const a = 0.25, b = Math.max(a + 0.5, dur * 0.68);
  const at = (i: number) => a + ((b - a) * i) / Math.max(1, total - 1);
  let n = 0;
  while (n < total && t >= at(n)) n++;
  const ROW = 92;
  return (
    <div style={{ background: "#14201a", height: SH, color: "#f1f7f3", position: "relative", overflow: "hidden" }}>
      <div style={{ position: "relative", zIndex: 2, background: "#14201a" }}>
        <NeighborsHeader sub="Hale Auto" />
        <div style={{ display: "flex", alignItems: "flex-end", padding: "18px 30px 16px", borderBottom: "2px solid #28402f" }}>
          <div>
            <div style={{ fontSize: 28, fontWeight: 800, color: "#a6c4b3" }}>Booking requests</div>
            <div style={{ fontSize: 100, fontWeight: 900, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{n}</div>
          </div>
          <div style={{ marginLeft: "auto", textAlign: "right" }}>
            <div style={{ fontSize: 26, fontWeight: 800, color: "#a6c4b3" }}>deposits</div>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#57d68d", fontVariantNumeric: "tabular-nums" }}>{`$${count(n * deposit)}`}</div>
          </div>
        </div>
      </div>
      {Array.from({ length: n }, (_, i) => n - 1 - i).slice(0, 8).map((i) => {
        const pushed = Array.from({ length: n - 1 - i }, (_, j) => easeOut(ramp(t, at(i + 1 + j), at(i + 1 + j) + 0.16))).reduce((x, y) => x + y, 0);
        const k = easeOut(ramp(t, at(i), at(i) + 0.18));
        return (
          <div key={i} style={{ position: "absolute", left: 0, right: 0, top: 314 + pushed * ROW, height: ROW, display: "flex", alignItems: "center", gap: 16, padding: "0 28px", opacity: k, transform: `translateX(${(1 - k) * 60}px)` }}>
            <Avatar name={NAMES[i % NAMES.length]} size={54} i={i} />
            <div style={{ lineHeight: 1.2 }}>
              <div style={{ fontSize: 29, fontWeight: 900 }}>{NAMES[i % NAMES.length]}</div>
              <div style={{ fontSize: 22, fontWeight: 700, color: "#9bb8a8" }}>{JOBS[i % JOBS.length]}</div>
            </div>
            <div style={{ marginLeft: "auto", textAlign: "right", color: "#57d68d", lineHeight: 1.1 }}>
              <div style={{ fontSize: 32, fontWeight: 900 }}>{`+$${count(deposit)}`}</div>
              <div style={{ fontSize: 20, fontWeight: 800 }}>deposit</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export const PhoneScreen: React.FC<{ screen: Screen; t: number; dur: number }> = ({ screen: s, t, dur }) => {
  switch (s.type) {
    case "dana_text": return <Thread contact="Dana" messages={s.messages ?? DANA} stamp="Tonight, 11:42 PM" t={t} dur={dur} />;
    case "ray_text": return <Thread contact="Ray" messages={s.messages ?? RAY} stamp="Today, 4:05 PM" t={t} dur={dur} />;
    case "clinic_appt": return <Clinic s={s} t={t} dur={dur} />;
    case "bank_balance": return <BankBalance s={s} t={t} dur={dur} />;
    case "neighbors_post": return <NeighborsPost s={s} t={t} dur={dur} />;
    case "bookings": return <Bookings s={s} t={t} dur={dur} />;
    case "balance_roll": return <BalanceRoll s={s} t={t} dur={dur} />;
  }
};
/** every screen starts with a dark header band, so the status bar is white on all of them */
export const statusColor = (_s: Screen) => "#ffffff";
