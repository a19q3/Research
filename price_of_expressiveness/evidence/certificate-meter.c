/* Isolate CKB VM costs of positional version comparisons in a resolved fixture. */
typedef unsigned long word;

static long syscall(long id, word p0, word p1, word p2, word p3, word p4) {
    register word a0 asm("a0") = p0;
    register word a1 asm("a1") = p1;
    register word a2 asm("a2") = p2;
    register word a3 asm("a3") = p3;
    register word a4 asm("a4") = p4;
    register long a7 asm("a7") = id;
    asm volatile("ecall" : "+r"(a0) : "r"(a1), "r"(a2), "r"(a3), "r"(a4), "r"(a7) : "memory");
    return a0;
}

static long load_version(word *buffer, word offset, word index, word source) {
    word length = sizeof(word);
    return syscall(2092, (word)buffer, (word)&length, offset, index, source);
}

void _start(void) {
    const word input = 1;
    const word dependency = 3;
    word count;
    long verdict = 0;
    if (load_version(&count, 0, 0, input)) {
        verdict = 2;
    } else {
        for (word i = 0; i < count; ++i) {
            word expected, actual;
            if (load_version(&expected, sizeof(word) * (i + 1), 0, input) ||
                load_version(&actual, 0, i + 1, dependency)) {
                verdict = 2;
                break;
            }
            if (expected != actual) {
                verdict = 1;
                break;
            }
        }
    }
    syscall(93, verdict, 0, 0, 0, 0);
    __builtin_unreachable();
}
