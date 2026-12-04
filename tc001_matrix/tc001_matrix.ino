#include <Adafruit_GFX.h>
#include <Adafruit_NeoPixel.h>

constexpr int Width = 32;
constexpr int Height = 8;
constexpr int GlyphWidth = 6;
constexpr size_t MaxText = 38;

Adafruit_NeoPixel pixels(Width * Height, 32, NEO_GRB + NEO_KHZ800);
GFXcanvas1 canvas(Width, Height);
String pending;
char line[120];
size_t lineLength = 0;
bool overflow = false;
int scroll = -24;
uint32_t lastFrame = 0;
unsigned int maxSpeed = 48;

void appendText(const char *text) {
  if (pending.isEmpty()) {
    scroll = -24;
    if (*text == ' ') ++text;
  }
  pending += text;
  if (pending.length() > MaxText) {
    // Keep the most recent words when speech outpaces the display.
    unsigned int cut = pending.length() - MaxText;
    int space = pending.indexOf(' ', cut);
    if (space >= 0 && space - static_cast<int>(cut) < 12) cut = space + 1;
    pending.remove(0, cut);
    scroll = 0;
  }
}

void readSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n') {
      line[lineLength] = '\0';
      if (!overflow && strcmp(line, "TC001?") == 0) {
        Serial.println("TC001-SUBTITLES/1");
      } else if (!overflow && strcmp(line, "SPD?") == 0) {
        Serial.printf("SPD %u\n", maxSpeed);
      } else if (!overflow && strncmp(line, "SPD ", 4) == 0) {
        char *end;
        long speed = strtol(line + 4, &end, 10);
        if (*end == '\0' && speed >= 20 && speed <= 76) maxSpeed = speed;
      } else if (!overflow && strncmp(line, "TXT ", 4) == 0) {
        appendText(line + 4);
      }
      overflow = false;
      lineLength = 0;
    } else if (ch != '\r' && !overflow) {
      if (lineLength < sizeof(line) - 1) line[lineLength++] = ch;
      else overflow = true;
    }
  }
}

void showText() {
  canvas.fillScreen(0);
  canvas.setCursor(-scroll, 0);
  canvas.print(pending);
  const uint32_t color = pixels.Color(205, 255, 170);
  for (int y = 0; y < Height; ++y) {
    for (int x = 0; x < Width; ++x) {
      int column = y % 2 == 0 ? x : Width - 1 - x;
      pixels.setPixelColor(y * Width + column, canvas.getPixel(x, y) ? color : 0);
    }
  }
  pixels.show();
}

void setup() {
  pinMode(15, INPUT_PULLDOWN);  // Keep the buzzer silent.
  Serial.begin(115200);
  pixels.begin();
  pixels.setBrightness(32);
  pixels.show();
  canvas.setTextWrap(false);
  pending.reserve(MaxText + sizeof(line));
}

void loop() {
  readSerial();
  if (pending.isEmpty()) return;

  const unsigned int targetSpeed = pending.length() > 24 ? maxSpeed : 38;
  const unsigned int speed = min(targetSpeed, maxSpeed);
  const uint32_t interval = (1000 + speed - 1) / speed;
  uint32_t now = millis();
  if (now - lastFrame < interval) return;
  lastFrame = now;
  ++scroll;
  if (scroll >= GlyphWidth) {
    pending.remove(0, 1);
    scroll -= GlyphWidth;
  }
  showText();
}
