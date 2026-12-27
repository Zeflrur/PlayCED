;; Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later
;;
;; The inner loops of `solve` in core/fdip_air.js as machine code: four numbers at a time on the vector unit of the processor. Every step does the
;; same operations in the same order as the JavaScript there, with a sum of its own for every fourth place, so both give the same bits; a test
;; compares them. Built with wabt (`wat2wasm air.wat`); the bytes stand in core/fdip_lanes.js as text. PlayCED itself needs no tool for it.
;; All numbers are 32-bit, only the sums are 64-bit. E, F, G: how open the way to the next cell is along x, y and z, D their sum, I is 1 / D or 0.
;; $X and $L: how far apart in bytes two cells are along y and z. All places point at the first cell of a stretch; $n, in bytes, is a multiple of 16.
(module
  (memory (export "memory") 1)
  (global $a (mut v128) (v128.const i64x2 0 0)) (global $b (mut v128) (v128.const i64x2 0 0)) (global $m (mut v128) (v128.const i64x2 0 0))
  (func (export "clear") (global.set $a (v128.const i64x2 0 0)) (global.set $b (v128.const i64x2 0 0)) (global.set $m (v128.const i64x2 0 0)))
  (func (export "sum") (result f64) (f64.add (f64.add (f64x2.extract_lane 0 (global.get $a)) (f64x2.extract_lane 1 (global.get $a))) (f64.add (f64x2.extract_lane 0 (global.get $b)) (f64x2.extract_lane 1 (global.get $b)))))
  (func (export "most") (result f64) (f64.promote_f32 (f32.max (f32.max (f32x4.extract_lane 0 (global.get $m)) (f32x4.extract_lane 1 (global.get $m))) (f32.max (f32x4.extract_lane 2 (global.get $m)) (f32x4.extract_lane 3 (global.get $m))))))
  (func $add (param $x v128) (param $y v128)
    (global.set $a (f64x2.add (global.get $a) (f64x2.mul (f64x2.promote_low_f32x4 (local.get $x)) (f64x2.promote_low_f32x4 (local.get $y)))))
    (global.set $b (f64x2.add (global.get $b) (f64x2.mul (f64x2.promote_low_f32x4 (i8x16.shuffle 8 9 10 11 12 13 14 15 8 9 10 11 12 13 14 15 (local.get $x) (local.get $x))) (f64x2.promote_low_f32x4 (i8x16.shuffle 8 9 10 11 12 13 14 15 8 9 10 11 12 13 14 15 (local.get $y) (local.get $y)))))))
  ;; to = the balance of s in every cell; adds s * to to the sum.
  (func (export "times") (param $n i32) (param $E i32) (param $F i32) (param $G i32) (param $D i32) (param $s i32) (param $to i32) (param $X i32) (param $L i32)
    (local $i i32) (local $f i32) (local $e i32) (local $v v128)
    (loop $next
      (local.set $f (i32.add (local.get $s) (local.get $i)))
      (local.set $v (f32x4.mul (v128.load (i32.add (local.get $D) (local.get $i))) (v128.load (local.get $f))))
      (local.set $e (i32.add (local.get $E) (local.get $i)))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (i32.sub (local.get $e) (i32.const 4))) (v128.load (i32.sub (local.get $f) (i32.const 4))))))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (local.get $e)) (v128.load offset=4 (local.get $f)))))
      (local.set $e (i32.add (local.get $F) (local.get $i)))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (i32.sub (local.get $e) (local.get $X))) (v128.load (i32.sub (local.get $f) (local.get $X))))))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (local.get $e)) (v128.load (i32.add (local.get $f) (local.get $X))))))
      (local.set $e (i32.add (local.get $G) (local.get $i)))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (i32.sub (local.get $e) (local.get $L))) (v128.load (i32.sub (local.get $f) (local.get $L))))))
      (local.set $v (f32x4.sub (local.get $v) (f32x4.mul (v128.load (local.get $e)) (v128.load (i32.add (local.get $f) (local.get $L))))))
      (v128.store (i32.add (local.get $to) (local.get $i)) (local.get $v))
      (call $add (v128.load (local.get $f)) (local.get $v))
      (br_if $next (i32.lt_u (local.tee $i (i32.add (local.get $i) (i32.const 16))) (local.get $n)))))
  ;; p += a s, r -= a w; adds r * (r * I) to the sum and keeps the largest |r| and |r * I|.
  (func (export "step") (param $n i32) (param $a f32) (param $p i32) (param $r i32) (param $s i32) (param $w i32) (param $I i32)
    (local $i i32) (local $A v128) (local $R v128) (local $U v128)
    (local.set $A (f32x4.splat (local.get $a)))
    (loop $next
      (v128.store (i32.add (local.get $p) (local.get $i)) (f32x4.add (v128.load (i32.add (local.get $p) (local.get $i))) (f32x4.mul (local.get $A) (v128.load (i32.add (local.get $s) (local.get $i))))))
      (local.set $R (f32x4.sub (v128.load (i32.add (local.get $r) (local.get $i))) (f32x4.mul (local.get $A) (v128.load (i32.add (local.get $w) (local.get $i))))))
      (v128.store (i32.add (local.get $r) (local.get $i)) (local.get $R))
      (local.set $U (f32x4.mul (local.get $R) (v128.load (i32.add (local.get $I) (local.get $i)))))
      (global.set $m (f32x4.max (f32x4.max (global.get $m) (f32x4.abs (local.get $R))) (f32x4.abs (local.get $U))))
      (call $add (local.get $R) (local.get $U))
      (br_if $next (i32.lt_u (local.tee $i (i32.add (local.get $i) (i32.const 16))) (local.get $n)))))
  ;; s = r * I + b s
  (func (export "turn") (param $n i32) (param $b f32) (param $r i32) (param $s i32) (param $I i32)
    (local $i i32) (local $B v128)
    (local.set $B (f32x4.splat (local.get $b)))
    (loop $next
      (v128.store (i32.add (local.get $s) (local.get $i)) (f32x4.add (f32x4.mul (v128.load (i32.add (local.get $r) (local.get $i))) (v128.load (i32.add (local.get $I) (local.get $i)))) (f32x4.mul (local.get $B) (v128.load (i32.add (local.get $s) (local.get $i))))))
      (br_if $next (i32.lt_u (local.tee $i (i32.add (local.get $i) (i32.const 16))) (local.get $n))))))
