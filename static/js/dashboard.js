document.querySelectorAll(".download-btn").forEach((btn) => {
  btn.addEventListener("click", function (e) {
    const original = this.textContent;
    this.textContent = "Preparing...";
    this.style.pointerEvents = "none";
    this.style.opacity = "0.65";

    // Large PNGs take a few seconds to embed — re-enable after 15s
    setTimeout(() => {
      this.textContent = original;
      this.style.pointerEvents = "";
      this.style.opacity = "";
    }, 15000);
  });
});
```

---

**Three things to add to your `.env` before running:**
```;
