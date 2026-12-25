const D = window.DATA;
const $ = id => document.getElementById(id);
const LOST = 0, LEFT = 1, WASTED = 2, MODEL = 2, EXPECTED = 2;      // EXPECTED: position of the 50% target
const START = {dept: "all", waste: 0, margin: D.base.margin * 100, lost: D.base.lost_share * 100, hold: D.base.holding * 100, lead: "h2"};
const money = v => v >= 999500 ? "$" + (v / 1e6).toFixed(2) + "M" : v >= 1000 ? "$" + Math.round(v / 1000) + "K" : "$" + Math.round(v);
const cents = v => "$" + v.toFixed(v < 0.1 ? 3 : 2);
const pct = v => (+(v * 100).toFixed(1)) + "%";
const NICE = {all: "All departments", FOODS: "Food", HOBBIES: "Hobbies", HOUSEHOLD: "Household"};
const name = d => d === "all" ? NICE.all : NICE[d.split("_")[0]] + " " + d.split("_")[1];

$("waste").max = D.waste.length - 1;
$("dept").append(...["all", ...D.depts].map(d => new Option(name(d), d)));

function read() {
  return {dept: $("dept").value, w: +$("waste").value, margin: $("margin").value / 100, lost: $("lost").value / 100, hold: $("hold").value / 100, lead: $("lead").value};
}
// Same formulas as unit_costs() in src/decide.py, per dollar of shelf price
const unit = s => ({miss: s.margin * s.lost, keep: (1 - s.margin) * s.hold / 52, waste: 1 - s.margin});
const parts = (x, u) => [x[LOST] * u.miss, x[LEFT] * u.keep, x[WASTED] * u.waste];
const sum = a => a.reduce((x, y) => x + y, 0);

// The setting is chosen on the earlier year; costs come from the later year.
function best(s, lead, m, d) {
  const u = unit(s), costs = D.tune[lead][m].map(k => sum(parts(k[d][s.w], u)));
  return costs.indexOf(Math.min(...costs));
}
function total(s, lead, m) {
  return sum(chosen(s).map(d => sum(parts(D.test[lead][m][best(s, lead, m, d)][d][s.w], unit(s)))));
}
const chosen = s => D.depts.map((_, i) => i).filter(i => s.dept === "all" || D.depts[i] === s.dept);

function el(tag, attrs, text) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (text != null) n.textContent = text;
  return n;
}
const cell = (tag, v) => { const c = document.createElement(tag); c.textContent = v; return c; };

const PARTS = [["Missed sales", "--miss"], ["Storage", "--hold"], ["Spoiled stock", "--waste"]];
let pick = () => {};                                 // shows the parts of one bar above the chart

function chart(curve, k, names, dept) {
  const shown = curve.slice(0, Math.max(10, k + 1)), svg = $("chart");
  const W = svg.clientWidth || 600, H = W > 520 ? 400 : 310, L = 52, T = 40, B = 48, base = H - B, tall = base - T;
  // very high bars are cut off so that the low point stays readable
  const low = Math.min(...shown.map(sum)), top = Math.min(Math.max(...shown.map(sum)), low * 5) || 1;
  const step = (W - L) / shown.length, bw = Math.min(step * 0.72, 44), size = 10 ** Math.floor(Math.log10(top));
  const tick = [0.2, 0.25, 0.5, 1, 2].map(v => v * size).find(v => top / v <= 5);
  const short = j => names[j].includes("+") ? "max" : names[j].replace("%", "");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("height", H);
  svg.setAttribute("aria-label", `Cheapest target ${names[k]}, ${money(sum(curve[k]))} a year. Use the arrow keys to read the other bars.`);
  $("chartTitle").textContent = `Yearly cost by stock target, ${dept === "all" ? "all departments" : name(dept)}`;
  svg.replaceChildren();
  for (let v = 0; v <= top * 1.001; v += tick) {
    const y = base - v / top * tall;
    svg.append(el("line", {x1: L, x2: W, y1: y, y2: y, stroke: v ? "var(--line)" : "var(--hold)"}), el("text", {x: L - 8, y: y + 4, "text-anchor": "end"}, v >= 1e6 ? "$" + +(v / 1e6).toFixed(2) + "M" : money(v)));
  }
  const marker = el("rect", {y: base + 6, width: Math.min(step, 44), height: 22, rx: 5, fill: "none", stroke: "var(--ink)"});
  svg.append(marker);
  let cut = false, at = k;
  shown.forEach((p, j) => {
    const cx = L + step * (j + 0.5), t = sum(p);
    let y = base, room = tall;
    PARTS.forEach(([, color], i) => {
      const h = Math.min(p[i] / top * tall, room);
      if (h > 0.5) svg.append(el("rect", {x: cx - bw / 2, y: y - h, width: bw, height: Math.max(h - 1.5, 0.5), fill: `var(${color})`}));
      y -= h; room -= h;
    });
    if (t > top * 1.001) { cut = true; svg.append(el("text", {x: cx, y: T - 8, "text-anchor": "middle"}, "↑")); }
    if (j === k) {                                    // yellow label on the advised target
      const w = 62, left = Math.min(Math.max(cx - w / 2, L), W - w), up = Math.max(y - 32, 2);
      svg.append(el("rect", {x: left, y: up, width: w, height: 24, rx: 3, fill: "var(--tag)"}), el("text", {x: left + w / 2, y: up + 17, "text-anchor": "middle", class: "tag"}, money(t)));
    }
    svg.append(el("text", {x: cx, y: base + 22, "text-anchor": "middle", ...(j === k && {class: "on"})}, short(j)));
    const hit = el("rect", {x: L + step * j, y: 0, width: step, height: H - 18, fill: "transparent"});
    hit.addEventListener("pointerenter", () => pick(j)); hit.addEventListener("pointerdown", () => pick(j));
    svg.append(hit);
  });
  svg.append(el("text", {x: L + (W - L) / 2, y: H - 3, "text-anchor": "middle"}, "Stock target (% of order periods covered)"));
  pick = j => {
    at = Math.min(Math.max(j, 0), shown.length - 1);
    marker.setAttribute("x", L + step * (at + 0.5) - Math.min(step, 44) / 2);
    const total = document.createElement("span"); total.append(`At ${names[at]}: `, cell("b", money(sum(shown[at]))));
    $("key").replaceChildren(total, ...PARTS.map(([label, color], i) => {
      const item = document.createElement("span"), dot = document.createElement("i");
      dot.style.background = `var(${color})`; item.append(dot, label + " ", cell("b", money(shown[at][i]))); return item;
    }));
  };
  svg.onpointerleave = () => pick(k);
  svg.onkeydown = e => { const d = {ArrowLeft: -1, ArrowRight: 1}[e.key]; if (d) { e.preventDefault(); pick(at + d); } };
  pick(k);
  // the curve is often flat around its low point, so say how far the target can move without costing much
  const near = shown.map((p, j) => sum(p) <= low * 1.05 ? j : -1).filter(j => j >= 0), a = names[near[0]], b = names[near.at(-1)];
  $("chartNote").textContent = `The yellow label marks the advised target, chosen on the year before. ${near.length > 1 ? `Targets from ${a} to ${b} cost within 5% of the lowest, so the exact choice matters little there. ` : ""}A 95% target means stock is enough in 95 of 100 order periods.${cut ? " Bars marked ↑ go higher than shown." : ""}`;
}

function draw() {
  const s = read(), u = unit(s), ds = chosen(s), names = D.settings.model, x = D.test[s.lead][MODEL];
  $("wasteV").textContent = pct(D.waste[s.w]); $("marginV").textContent = pct(s.margin);
  $("lostV").textContent = pct(s.lost); $("holdV").textContent = pct(s.hold);
  $("waste").setAttribute("aria-valuetext", pct(D.waste[s.w]));

  const demand = ds.map(d => D.demand[s.lead][d]);
  const usual = m => {                                  // the setting that covers the most sales
    const weight = {};
    ds.forEach((d, i) => { const b = best(s, s.lead, m, d); weight[b] = (weight[b] || 0) + demand[i]; });
    return +Object.keys(weight).sort((a, b) => weight[b] - weight[a])[0];
  };
  const picks = ds.map(d => best(s, s.lead, MODEL, d)), k = usual(MODEL);
  const same = picks.filter(p => p === k).length;

  // same target for all chosen departments: missed, storage, spoiled
  const curve = names.map((_, j) => ds.map(d => parts(x[j][d][s.w], u)).reduce((a, b) => a.map((v, i) => v + b[i])));

  // advice
  const cover = names[k].includes("+") ? "more than 99.5%" : names[k];
  $("verdict").textContent = k === 0 ? "Stock very little, or have it delivered more often" : k < EXPECTED ? `Keep stock low and cover demand ${cover} of the time`
    : k === EXPECTED ? "Order only what you expect to sell" : `Order enough to cover demand ${cover} of the time`;
  const other = k > EXPECTED ? EXPECTED : names.indexOf("95%"), b = document.createElement("strong");
  b.textContent = `${money(sum(curve[k]))} a year`;
  $("price").replaceChildren("In this simulation that costs ", b, k > EXPECTED ? `. With no extra stock it would be ${money(sum(curve[other]))}.` : `. Covering demand 95% of the time would cost ${money(sum(curve[other]))}.`);
  const left = sum(ds.map((d, i) => x[picks[i]][d][s.w][LEFT])), lost = sum(ds.map((d, i) => x[picks[i]][d][s.w][LOST])), dem = sum(demand);
  $("why").textContent = (k > EXPECTED ? `A missed sale of a $10 product costs ${cents(10 * u.miss)}, as much as storing a spare one for ${Math.round(u.miss / u.keep)} weeks (${cents(10 * u.keep)} a week).`
    : `One spoiled unit costs as much as ${(u.waste / u.miss).toFixed(1)} missed sales.`)
    + ` You would meet ${Math.round(100 * (1 - lost / dem))}% of demand by value and end an average week with ${(left / dem).toFixed(1)} weeks of sales on the shelf.`
    + (k === 0 ? " This is the lowest target tested, so the exact level is uncertain." : "")
    + (ds.length > 1 && same < ds.length ? ` This target is best in ${same} of ${ds.length} departments; pick one to see its own.` : "");

  chart(curve, k, names, s.dept);

  // rules
  const cost = D.methods.map((_, m) => total(s, s.lead, m)), max = Math.max(...cost);
  const save = Math.min(cost[0], cost[1]) - cost[2], per = 1000 * save / dem;
  $("rulesTitle").textContent = save > 0 ? `The forecast model saves ${money(save)} a year over the best simple rule` : `A simple rule does as well as the forecast model here`;
  const period = s.lead === "h2" ? 2 : 1, wk = n => `${n} week${n === 1 ? "" : "s"}`;
  const fixed = period + parseFloat(D.settings.cover[usual(0)]), sd = parseFloat(D.settings.textbook[usual(1)]);
  const RULES = [["Fixed weeks of stock", `Bring stock up to ${wk(fixed)} of recent average sales for every product`],
    ["Safety stock from past variation", `Bring stock up to ${wk(period)} of recent average sales${sd ? `, ${sd > 0 ? "plus" : "minus"} ${Math.abs(sd)} standard deviation${Math.abs(sd) === 1 ? "" : "s"} of that product's sales over the same period` : ""}`],
    ["Forecast model", `Bring stock up to the ${names[k]} target, using season, holidays, price and recent trend`]];
  $("rules").replaceChildren(...RULES.map(([title, how], m) => {
    const r = document.createElement("div"), bar = document.createElement("i");
    r.className = "rule"; bar.style.width = 100 * cost[m] / max + "%";
    if (m === MODEL) bar.style.background = "var(--ink)";
    r.append(...[["b", title], ["b", money(cost[m])]].map(([tag, v]) => cell(tag, v)), bar, cell("span", how));
    return r;
  }));
  const change = Math.abs(total(s, s.lead === "h2" ? "h1" : "h2", MODEL) - cost[2]);
  $("speed").textContent = (save > 0 ? `That is $${per.toFixed(2)} for every $1,000 of sales. ` : "")
    + (s.lead === "h2" ? `Delivery before the next week starts would save ${money(change)} more, before extra transport cost.` : `With delivery a week after ordering, the model would cost ${money(change)} more.`);

  // table
  const row = (tag, vs) => { const r = document.createElement("tr"); r.append(...vs.map(v => cell(tag, v))); return r; };
  $("table").replaceChildren(row("th", ["Stock target", "Missed sales", "Storage", "Spoiled stock", "Total"]),
    ...curve.map((p, j) => row("td", [names[j], ...p.map(money), money(sum(p))])));
}

function set(v) { for (const k in START) $(k).value = v[k]; draw(); }
$("form").addEventListener("input", draw);
$("form").addEventListener("submit", e => e.preventDefault());
$("reset").addEventListener("click", () => set(START));
set(START);
let width = $("chart").clientWidth;
new ResizeObserver(() => { const w = $("chart").clientWidth; if (w !== width) { width = w; draw(); } }).observe($("chart"));
