const glyphs = {
  S: ["111","100","100","111","001","001","111"],
  A: ["010","101","101","111","101","101","101"],
  L: ["100","100","100","100","100","100","111"],
  U: ["101","101","101","101","101","101","111"],
  T: ["111","010","010","010","010","010","010"],
};
const canvas = document.querySelector("#matrix");
const context = canvas.getContext("2d");
const word = "SALUT";
for (let y = 0; y < 8; y++) {
  for (let x = 0; x < 32; x++) {
    const column = x - 6;
    const glyph = word[Math.floor(column / 4)];
    const on = glyphs[glyph]?.[y]?.[column % 4] === "1";
    context.fillStyle = on ? "#c5f78c" : "#28372d";
    context.shadowColor = "#8cdb46";
    context.shadowBlur = on ? 12 : 0;
    context.beginPath();
    context.arc(x * 20 + 10, y * 20 + 10, 5.6, 0, Math.PI * 2);
    context.fill();
  }
}
