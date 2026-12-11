// Shared browser helpers for the drill/vocab/dictation pages.
// ---------------------------------------------------------------
// Polish TTS: find a Polish voice so Polish is never read with an
// English one, and prime the async voice list.
function plVoice() {
  return speechSynthesis.getVoices().find(v => v.lang.startsWith("pl"));
}

function primeVoices() {
  if ("speechSynthesis" in window) speechSynthesis.getVoices();
}

// Speak one utterance of Polish text with the Polish voice.
function speak(text) {
  if (!("speechSynthesis" in window)) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "pl-PL";
  const v = plVoice();
  if (v) u.voice = v;
  speechSynthesis.cancel();   // stop anything still playing
  speechSynthesis.speak(u);
}

// The "today: X/Y" progress chip on the drill and vocab pages.
function updateTodayChip(correct, answered) {
  document.getElementById("todayChip").textContent =
    `today: ${correct}/${answered}`;
}
