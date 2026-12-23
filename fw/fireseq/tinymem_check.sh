#!/bin/sh
# tinymem_check.sh <elf>: none of tinymem.c's routines may jump to or call any of them (the compiler can turn a loop, or a
# call, back into the very function it is in: the Fire then hangs at power-on, 2026-12-22). Run by the Makefile.
arm-none-eabi-objdump -d "$1" | awk '
    /^[0-9a-f]+ <.*>:$/ { f = $2; gsub(/[<>:]/, "", f); own = f ~ /^(memcpy|memmove|memset|memcmp|strlen|strcpy|move)$/; if (own) seen[f] = 1; next }
    own { for (i = 3; i <= NF; i++) if ($i ~ /^<(memcpy|memmove|memset|memcmp|strlen|strcpy|move)>$/ && !($i == "<move>" && f != "move")) { print "tinymem_check: " f " reaches " $i; bad = 1 } }
    END { n = split("memcpy memmove memset memcmp strlen strcpy move", w, " "); for (i = 1; i <= n; i++) if (!(w[i] in seen)) { print "tinymem_check: no " w[i] " in the image"; bad = 1 }
          if (!bad) print "tinymem_check: OK"; exit bad }'
