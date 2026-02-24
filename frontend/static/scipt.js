// document.querySelector("textarea")?.addEventListener("input", () => {
//     const btn = document.querySelector("button");
//     btn.innerText = "Analyzing...";
//     setTimeout(() => { btn.innerText = "Analyze Comment 🚀"; }, 300);
// });
// Small UX: show analyzing text when typing
document.querySelector("textarea")?.addEventListener("input", () => {
    const btn = document.querySelector("button");
    btn.innerText = "Analyzing...";
    setTimeout(() => {
        btn.innerText = "Analyze Comment 🚀";
    }, 300);
});
