enum IrKey {
    IR_KEY_0 = 0x16,
    IR_KEY_1 = 0x0C,
    IR_KEY_2 = 0x18,
    IR_KEY_3 = 0x5E,
    IR_KEY_4 = 0x08,
    IR_KEY_5 = 0x1C,
    IR_KEY_6 = 0x5A,
    IR_KEY_7 = 0x42,
    IR_KEY_8 = 0x52,
    IR_KEY_9 = 0x4A,
    IR_KEY_MINUS = 0x07,
    IR_KEY_PLUS = 0x15,
    IR_KEY_CHANNEL_MINUS = 0x45,
    IR_KEY_CHANNEL = 0x46,
    IR_KEY_CHANNEL_PLUS = 0x47,
    IR_KEY_PREVIOUS = 0x44,
    IR_KEY_PLAY = 0x43,
    IR_KEY_EQ = 0x09,
    IR_KEY_PLUS_100 = 0x19,
    IR_KEY_MINUS_100 = 0x0D,
};

extern char getIrRemoteLetter(int code);