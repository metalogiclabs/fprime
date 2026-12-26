package Restart {
    private import ScalarValues::*;
    calc def nextId {
        in lastReserved : Integer;
        in capacity : Integer;
        return : Integer;
        if lastReserved < capacity ? lastReserved + 1 else 0
    }
    calc def afterBoot {
        in durable : Integer;
        in restore : Boolean;
        return : Integer;
        if restore ? durable else 0
    }
    calc def accepted {
        in retainedThrough : Integer;
        in candidate : Integer;
        return : Boolean;
        candidate > retainedThrough
    }
    constraint volatileReuses { not accepted(6, nextId(afterBoot(6, false), 7)) }
    constraint durableFresh { accepted(6, nextId(afterBoot(6, true), 7)) }
    constraint crashBeforeTransmit { nextId(afterBoot(6, true), 7) == 7 and accepted(5, 7) }
    constraint exhausted { nextId(afterBoot(7, true), 7) == 0 }
}
