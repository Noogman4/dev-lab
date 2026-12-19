(() => {
  const greeting = document.querySelector(".christmas");
  const now = new Date();
  if (
    !greeting?.showModal || location.hash ||
    now.getFullYear() !== 2026 || now.getMonth() !== 11
  ) return;

  const seen = "netmonroots-christmas-2026";
  try {
    if (sessionStorage.getItem(seen)) return;
    sessionStorage.setItem(seen, "1");
  } catch {
    // The greeting also works when browser storage is disabled.
  }

  const en = document.documentElement.lang === "en";
  const audio = greeting.querySelector("audio");
  const music = greeting.querySelector(".christmas-music");
  const label = music.querySelector("span");
  const timer = greeting.querySelector(".christmas-timer");
  const volume = 0.4;
  let remaining = 12;
  let interval;
  let fade;

  function fadeOut() {
    const start = performance.now();
    const step = () => {
      const progress = (performance.now() - start) / 1000;
      audio.volume = volume * Math.max(0, 1 - progress);
      if (progress < 1) fade = requestAnimationFrame(step);
    };
    step();
  }

  function setCountdown(running) {
    clearInterval(interval);
    cancelAnimationFrame(fade);
    audio.volume = volume;
    interval = undefined;
    if (running) {
      timer.setAttribute("aria-label", en ? "Pause countdown" : "Countdown anhalten");
      const update = () => {
        timer.textContent = en ? `Ⅱ   Continue in ${remaining} s` : `Ⅱ   Weiter in ${remaining} s`;
      };
      update();
      interval = setInterval(() => {
        if (document.hidden) return;
        remaining -= 1;
        if (remaining === 0) return greeting.close();
        if (remaining === 1 && !audio.paused) fadeOut();
        update();
      }, 1000);
    } else {
      timer.removeAttribute("aria-label");
      timer.textContent = en ? "▷   Resume countdown" : "▷   Countdown fortsetzen";
    }
  }

  function updateMusic() {
    label.textContent = audio.paused
      ? (en ? "Play music" : "Musik an")
      : (en ? "Pause music" : "Musik aus");
  }

  function play(manual = false) {
    audio.play().catch(() => {
      // Autoplay may need a user gesture. Keep the play button available.
      updateMusic();
      if (manual && greeting.open && audio.paused) setCountdown(true);
    });
  }

  function stop() {
    clearInterval(interval);
    cancelAnimationFrame(fade);
    audio.pause();
  }

  greeting.addEventListener("close", stop);
  window.addEventListener("pagehide", () => {
    stop();
    greeting.close();
  }, { once: true });
  timer.addEventListener("click", () => setCountdown(!interval));
  music.addEventListener("click", () => {
    if (audio.paused) {
      setCountdown(false);
      play(true);
    } else {
      audio.pause();
      setCountdown(true);
    }
  });
  audio.addEventListener("play", updateMusic);
  audio.addEventListener("pause", updateMusic);
  audio.addEventListener("ended", () => greeting.close());
  audio.addEventListener("error", () => {
    music.hidden = true;
    if (greeting.open && !interval) setCountdown(true);
  });

  greeting.showModal();
  setCountdown(true);
  music.hidden = false;
  play();
})();
