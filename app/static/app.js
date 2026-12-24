const $ = (id) => document.getElementById(id);
const MAX_MS = 28000;
const PROBLEMS = {
  credits: "The app has run out of credits.", busy: "Too many people right now. Try again in a minute.",
  unavailable: "The speech service did not answer. Try again, you lose no marks.", too_big: "That recording was too long.",
};
let questions = [], index = 0, stage = "option", retried = false;
let recorder = null, holding = false, busy = false;

// textContent only: a transcript must never be treated as HTML.
function add(parent, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}
const show = (id, on) => { $(id).hidden = !on; };

function showQuestion() {
  const q = questions[index];
  stage = "option"; retried = false;
  $("card").replaceChildren(); $("result").replaceChildren(); $("status").textContent = "";
  add($("card"), "h2", q.question);
  for (const [key, text] of Object.entries(q.options)) {
    add($("card"), "button", `${key}. ${text}`).onclick = () => { if (stage === "option") send({ text: key }); };
  }
  show("talk", true); show("typed", true); show("again", false); show("next", false);
}

function askWhy() {
  stage = "why"; retried = false;
  $("card").replaceChildren();
  add($("card"), "h2", questions[index].question);
  add($("card"), "h1", "Why?");
  show("talk", true); show("typed", true); show("again", false);
}

async function send({ text, audio }) {
  if (busy) return;
  busy = true;
  const wasStage = stage, started = performance.now(), form = new FormData();
  form.append("question_id", questions[index].id);
  if (audio) form.append("audio", audio, "answer"); else form.append("text", text);
  $("status").textContent = "Hmm…";
  try {
    const reply = await fetch(wasStage === "option" ? "/api/option" : "/api/explain", { method: "POST", body: form });
    const data = await reply.json();
    if (!reply.ok) throw new Error(PROBLEMS[data.error] || "Something went wrong. Try again, you lose no marks.");
    const total = ((performance.now() - started) / 1000).toFixed(1);
    $("status").textContent = `I heard: "${data.heard}"`;
    if (data.retry) {
      add($("status"), "div", wasStage === "option" ? "I didn't catch an option. Say A, B, C or D." : "I didn't hear a reason. Try again, you lose no marks.");
    } else if (wasStage === "option") showOption(data);
    else showMarks(data, total);
  } catch (error) {
    $("status").textContent = error instanceof TypeError ? "No internet. Try again, you lose no marks." : error.message;
  } finally { busy = false; }
}

function showOption(data) {
  $("result").replaceChildren();
  add($("result"), "p", data.correct ? `${data.chosen} is right. ${data.marks} marks.` : `You said ${data.chosen}. Right answer: ${data.answer}. ${data.answer_text}`);
  if (data.correct) askWhy();
  else finish();
}

function showMarks(data, total) {
  const box = $("result");
  box.replaceChildren();
  add(box, "h2", `Explanation: ${data.marks} / 8`);
  for (const p of data.points) add(box, "p", `${p.earned ? "✓" : "✗"} (${p.marks}) ${p.earned ? p.idea : p.missing}`);
  if (data.wrong_claim) add(box, "p", "−2: something you said was wrong.");
  add(box, "p", `Time: hearing ${data.seconds.hearing}s, judging ${data.seconds.judging}s, total ${total}s`).className = "small";
  finish();
}

function finish() {
  show("talk", false); show("typed", false);
  show("again", !retried); show("next", true);
}

$("again").onclick = () => {
  const wasWhy = stage === "why";
  if (wasWhy) askWhy(); else showQuestion();
  retried = true;
  $("result").replaceChildren(); $("status").textContent = "";
};
$("next").onclick = () => { index = (index + 1) % questions.length; showQuestion(); };
$("typed").onsubmit = (event) => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (text) { $("text").value = ""; send({ text }); }
};

async function startTalking(event) {
  event.preventDefault();
  if (busy || holding) return;
  holding = true;
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch { holding = false; $("status").textContent = "The microphone is blocked. Type your answer instead."; return; }
  const stopMic = () => stream.getTracks().forEach((track) => track.stop());
  if (!holding) { stopMic(); $("status").textContent = "Microphone ready. Hold the button while you speak."; return; }
  const chunks = [], began = performance.now();
  recorder = new MediaRecorder(stream, { audioBitsPerSecond: 32000 });
  recorder.ondataavailable = (e) => chunks.push(e.data);
  const limit = setTimeout(stopTalking, MAX_MS);
  recorder.onstop = () => {
    clearTimeout(limit); stopMic(); $("talk").classList.remove("on");
    if (performance.now() - began < 400) { $("status").textContent = "Hold the button while you speak."; return; }
    send({ audio: new Blob(chunks, { type: recorder.mimeType }) });
  };
  recorder.start();
  $("talk").classList.add("on"); $("status").textContent = "Listening…";
}
function stopTalking() {
  holding = false;
  if (recorder?.state === "recording") recorder.stop();
}
$("talk").onpointerdown = startTalking;
$("talk").oncontextmenu = (event) => event.preventDefault();
addEventListener("pointerup", stopTalking);
addEventListener("pointercancel", stopTalking);

fetch("/api/questions").then((r) => r.json()).then((list) => {
  questions = list;
  if (list.length) showQuestion();
  else $("card").textContent = 'No checked questions yet. Read app/questions.json and set "checked" to true.';
}).catch(() => { $("card").textContent = "Could not load the questions. Refresh the page."; });
