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
function hover(node, text) {
  const tip = $("tip");
  const show = e => {
    tip.textContent = text; tip.style.opacity = 1;
    tip.style.left = Math.max(8, Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8)) + "px";
    tip.style.top = Math.max(8, e.clientY - tip.offsetHeight - 12) + "px";
  };
  node.addEventListener("pointermove", show); node.addEventListener("pointerdown", show);
  node.addEventListener("pointerleave", () => { tip.style.opacity = 0; });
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

  // advice
  const extra = names[k].includes("+"), cover = extra ? "more than 99.5%" : names[k];
  $("verdict").textContent = k === 0 ? "Stock very little, or have it delivered more often" : k < EXPECTED ? `Run lean: cover demand ${cover} of the time`
    : k === EXPECTED ? "Order expected demand, with no extra" : `Hold extra: cover demand ${cover} of the time`;
  const weeks = u.miss / u.keep, units = u.waste / u.miss;
  $("why").textContent = (k > EXPECTED ? `Too little stock costs more here. Missing a sale costs as much as storing a spare unit for ${Math.round(weeks)} weeks.`
    : `Too much stock costs more here. One spoiled unit costs as much as ${units.toFixed(1)} missed sales.`)
    + (k === 0 ? " This is the lowest target tested, so the exact level is uncertain." : "")
    + (ds.length > 1 && same < ds.length ? ` This target is best in ${same} of ${ds.length} departments; pick one to see its own.` : "");
  const left = sum(ds.map((d, i) => x[picks[i]][d][s.w][LEFT])), lost = sum(ds.map((d, i) => x[picks[i]][d][s.w][LOST])), dem = sum(demand);
  const fact = (b, t) => { const li = document.createElement("li"), n = document.createElement("b"); n.textContent = b; li.append(n, t); return li; };
  $("facts").replaceChildren(
    fact((left / dem).toFixed(1) + " weeks", "of sales left on the shelf at the end of an average week"),
    fact(Math.round(100 * (1 - lost / dem)) + "%", "of demand met, by value"),
    fact(cents(10 * u.miss), `lost per missed sale of a $10 product, against ${cents(10 * u.keep)} a week to store a spare one`));

  // cost curve: same target for all chosen departments
  const curve = names.map((_, j) => ds.map(d => parts(x[j][d][s.w], u)).reduce((a, b) => a.map((v, i) => v + b[i])));
  const shown = curve.slice(0, Math.max(10, k + 1));
  $("chartTitle").textContent = `Yearly cost of each stock target, ${s.dept === "all" ? "all departments" : name(s.dept)}`;
  const svg = $("chart"), W = svg.clientWidth || 600, H = W > 600 ? 330 : 270, B = 44, T = 26, L = 4;
  // very high bars are cut off so that the low point stays readable
  const low = Math.min(...shown.map(sum)), top = Math.min(Math.max(...shown.map(sum)), low * 5), step = (W - L) / shown.length, bw = Math.min(step - 4, 48);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("height", H);
  svg.setAttribute("aria-label", `Cheapest target ${names[k]}, ${money(sum(curve[k]))} a year`);
  svg.replaceChildren(el("line", {x1: 0, x2: W, y1: H - B, y2: H - B, stroke: "var(--grey)"}));
  let cut = false;
  shown.forEach((p, j) => {
    const cx = L + step * j + step / 2, t = sum(p);
    let y = H - B, room = H - B - T;
    ["--miss", "--hold", "--waste"].forEach((c, i) => {
      const h = Math.min(p[i] / top * (H - B - T), room);
      if (h > 0.5) svg.append(el("rect", {x: cx - bw / 2, y: y - h, width: bw, height: Math.max(h - 1.5, 0.5), fill: `var(${c})`, rx: 2, opacity: j === k ? 1 : 0.5}));
      y -= h; room -= h;
    });
    if (t > top * 1.001) { cut = true; svg.append(el("text", {x: cx, y: T - 6, "text-anchor": "middle"}, "↑")); }
    if (j === k) svg.append(el("text", {x: Math.min(Math.max(cx, 30), W - 30), y: y - 7, "text-anchor": "middle", class: "ink"}, money(t)));
    const label = names[j].includes("+") ? "max" : names[j];
    if (step > 42 || j === k || (j % 2 === k % 2 && Math.abs(j - k) > 1)) svg.append(el("text", {x: cx, y: H - B + 18, "text-anchor": "middle", ...(j === k && {class: "ink"})}, label));
    const hit = el("rect", {x: L + step * j, y: 0, width: step, height: H - B, fill: "transparent"});
    hover(hit, `Target ${names[j]}: ${money(t)} a year\nMissed sales ${money(p[0])}\nStorage ${money(p[1])}\nSpoiled stock ${money(p[2])}`);
    svg.append(hit);
  });
  svg.append(el("text", {x: W / 2, y: H - 4, "text-anchor": "middle"}, "How often the stock should cover demand"));
  $("chartNote").textContent = `A 95% target means stock is enough in 95 of 100 order periods. The strong bar is the advised target, chosen on the year before.${cut ? " Bars marked ↑ go higher than shown." : ""}`;

  // rules
  const cost = D.methods.map((_, m) => total(s, s.lead, m)), max = Math.max(...cost);
  const save = Math.min(cost[0], cost[1]) - cost[2], per = 1000 * save / dem;
  $("rulesTitle").textContent = save > 0 ? `The forecast model saves ${money(save)} a year over the best simple rule` : `A simple rule does as well as the forecast model here`;
  const period = s.lead === "h2" ? 2 : 1, wk = n => `${n} week${n === 1 ? "" : "s"}`;
  const fixed = period + parseFloat(D.settings.cover[usual(0)]), sd = parseFloat(D.settings.textbook[usual(1)]);
  const RULES = [["Fixed weeks of stock", `Bring stock up to ${wk(fixed)} of recent average sales for every product`],
    ["Safety stock from past variation", `Bring stock up to ${wk(period)} of recent average sales${sd ? `, ${sd > 0 ? "plus" : "minus"} ${Math.abs(sd)} standard deviation${Math.abs(sd) === 1 ? "" : "s"} of that product's sales over the same period` : ""}`],
    ["Forecast model", `Bring stock up to the ${names[k]} target, using season, holidays, price and recent trend`]];
  $("rules").replaceChildren(...RULES.map(([a, b], m) => {
    const r = document.createElement("div"), t = document.createElement("div"), n = document.createElement("b"), sm = document.createElement("small"), bar = document.createElement("div"), i = document.createElement("i");
    r.className = "rule"; bar.className = "bar"; n.textContent = a; sm.textContent = b; t.append(n, sm);
    i.style.width = `calc((100% - 70px) * ${cost[m] / max})`; if (m === MODEL) i.style.background = "var(--hold)";
    bar.append(i, money(cost[m])); r.append(t, bar); return r;
  }));
  const other = s.lead === "h2" ? "h1" : "h2", change = Math.abs(total(s, other, MODEL) - cost[2]);
  $("speed").textContent = (save > 0 ? `That is $${per.toFixed(2)} for every $1,000 of sales. ` : "")
    + (s.lead === "h2" ? `Delivery before the next week starts would save ${money(change)} more, before extra transport cost.` : `With delivery a week after ordering, the model would cost ${money(change)} more.`);

  // table
  const cell = (tag, v) => { const c = document.createElement(tag); c.textContent = v; return c; };
  const row = (tag, vs) => { const r = document.createElement("tr"); r.append(...vs.map(v => cell(tag, v))); return r; };
  $("table").replaceChildren(row("th", ["Stock target", "Missed sales", "Storage", "Spoiled stock", "Total"]),
    ...curve.map((p, j) => row("td", [names[j], ...p.map(money), money(sum(p))])));
}

function set(v) { for (const k in START) $(k).value = v[k]; draw(); }
$("form").addEventListener("input", draw);
$("form").addEventListener("submit", e => e.preventDefault());
$("reset").addEventListener("click", () => set(START));
if (matchMedia("(max-width:800px)").matches) $("more").open = false;      // answer in view on a phone
set(START);
let width = $("chart").clientWidth;
new ResizeObserver(() => { const w = $("chart").clientWidth; if (w !== width) { width = w; draw(); } }).observe($("chart"));
