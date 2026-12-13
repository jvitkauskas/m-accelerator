// SPDX-License-Identifier: CC0-1.0
// Independent full-clock PIO watchers. Each latches a high and counts
// completed pulses in X. No FIFO traffic in the observation loop.
static void watch(unsigned sm, unsigned pin) {
    unsigned pc = 4 * sm;
    PIO p = pio0;
    p->instr_mem[pc]     = pio_encode_wait_gpio(true, pin);
    p->instr_mem[pc + 1] = pio_encode_irq_set(false, sm);
    p->instr_mem[pc + 2] = pio_encode_wait_gpio(false, pin);
    p->instr_mem[pc + 3] = pio_encode_jmp_x_dec(pc);
    pio_sm_config c = pio_get_default_sm_config();
    sm_config_set_wrap(&c, pc, pc + 3);
    pio_sm_init(p, sm, pc, &c);
    pio_sm_exec(p, sm, pio_encode_mov_not(pio_x, pio_null));
    pio_interrupt_clear(p, sm);
    pio_sm_set_enabled(p, sm, true);
}
