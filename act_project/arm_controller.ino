// PythonからUSBシリアルで送るコマンド（57600bps、末尾に改行\n）。
// START 2 114 : 肩を有効化し、114度を指示する（無効な関節にのみ使用）。
// ANGLE 2 115 : 有効な肩へ115度を直接指示する。
// OFF 2       : 肩の制御信号を解除する。電源自体は切らない。
// STATUS      : 全5関節の有効状態と最後の指令角度を返す（実測値ではない）。
// 関節番号：1=台座、2=肩、3=肘、4=手首、5=グリッパー。
// 角度範囲：関節1〜4は0〜180度、グリッパーは50〜150度。
// 各コマンドの応答末尾はDONE。STOP・STEP・MOVE・JOG・SPEEDはPython側で処理する。

#include <Servo.h>
#include <stdio.h>   // sscanf：受信した文字列から命令・番号・角度を取り出す。
#include <string.h>  // strcmp：命令の文字列を比較する。

const byte PINS[5] = {9, 6, 5, 3, 11};  // 台座・肩・肘・手首・グリッパー
Servo motors[5];
int angles[5] = {90, 90, 90, 90, 90};  // 最後に受信した角度。ただし受信前は仮の90度。
char line[12];  // 最長の命令11文字＋終端の'\0'。
byte length = 0;
bool overflow = false;

// 改行まで受信したら呼ぶ。角度の計算・補間・速度調整はPython側で行う。
void processCommand() {
  char command[8], extra;
  int joint = 0, angle = 0;
  int count = sscanf(line, "%7s %1d %3d %c", command, &joint, &angle, &extra);

  // STATUS
  if (count == 1 && strcmp(command, "STATUS") == 0) {
    for (byte i = 0; i < 5; ++i) {
      Serial.print(i + 1);
      Serial.print(motors[i].attached() ? " ON commanded=" : " OFF last-commanded=");
      Serial.println(angles[i]);
    }

  // OFF
  } else if (count == 2 && joint >= 1 && joint <= 5 && strcmp(command, "OFF") == 0) {
    motors[joint - 1].detach();  // 制御信号を解除。電源自体は切らない。

  // START or ANGLE
  } else if (count == 3 && joint >= 1 && joint <= 5 &&
             angle >= (joint == 5 ? 50 : 0) && angle <= (joint == 5 ? 150 : 180) &&
             (strcmp(command, "START") == 0 || strcmp(command, "ANGLE") == 0)) {
    byte i = joint - 1;
    bool start = strcmp(command, "START") == 0;
    if (start == motors[i].attached()) {
      Serial.println(F("ERROR: START requires OFF; ANGLE requires ON"));
      return;
    }
    // 受信した角度をそのままサーボへ渡す。STARTだけ制御ピンも有効化する。
    motors[i].write(angle);
    if (start) motors[i].attach(PINS[i]);
    angles[i] = angle;
  } else {
    Serial.println(F("ERROR: invalid command or angle"));
  }
}

// 起動時はサーボを有効化せず、PCとの通信だけを開始する。
void setup() {
  Serial.begin(57600);
  Serial.println(F("ARM_CONTROLLER"));
}

// 1文字ずつため、改行が届いたら処理する。DONEはPCへの応答終了通知。
void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\r' || c == '\n') {
      if (length || overflow) {
        line[length] = '\0';
        if (overflow) Serial.println(F("ERROR: line too long"));
        else processCommand();
        Serial.println(F("DONE"));
      }
      length = 0;
      overflow = false;
    } else if (length < sizeof(line) - 1) {
      line[length++] = c;
    } else {
      overflow = true;
    }
  }
}
