#!/usr/bin/env python3
from math import exp

# Next word after "The boss drops": coin or fork.
drops = ["coin", "coin", "coin", "fork"]
target = drops.count("coin") / len(drops)
w = 0.0
learning_rate = 1.0

for step in range(20):
    p = 1 / (1 + exp(-w))
    print(f"{step:2}  w = {w:6.3f}  P(coin) = {p:5.1%}")
    gradient = p - target
    w -= learning_rate * gradient

p = 1 / (1 + exp(-w))
print(f"Final P(coin) = {p:.1%}")
