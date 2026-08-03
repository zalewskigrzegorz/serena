use helpers/math.nu *

# Sum a list of integers by repeatedly calling `add`.
def total [nums: list<int>] {
    $nums | reduce --fold 0 {|it, acc| add $acc $it }
}

# Entry point that exercises the helper commands.
def main [] {
    let sum = (add 5 3)
    let diff = (subtract 10 4)
    let running = (total [1 2 3])
    print $sum
    print $diff
    print $running
}
