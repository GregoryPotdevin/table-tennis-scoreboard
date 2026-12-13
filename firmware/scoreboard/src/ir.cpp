#include "ir.h"

char getIrRemoteLetter(int code) {
    switch (code) {
        case IR_KEY_0:
            return '0';
        case IR_KEY_1:
            return '1';
        case IR_KEY_2:
            return '2';
        case IR_KEY_3:
            return '3';
        case IR_KEY_4:
            return '4';
        case IR_KEY_5:
            return '5';
        case IR_KEY_6:
            return '6';
        case IR_KEY_7:
            return '7';
        case IR_KEY_8:
            return '8';
        case IR_KEY_9:
            return '9';
        case IR_KEY_MINUS:
            return '-';
        case IR_KEY_PLUS:
            return '+';
        default:
            return 0;
    }
}
