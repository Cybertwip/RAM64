#!/bin/sh
set -eu
cd "$(dirname "$0")"
for arch in arm64 x86_64; do
  for demo in return42 arithmetic data; do
    clang -target "$arch-apple-macos11" -c "${arch}_${demo}.s" -o "${arch}_${demo}.o"
    llvm-objcopy --dump-section "__TEXT,__text=${arch}_${demo}.bin" "${arch}_${demo}.o"
  done
done
