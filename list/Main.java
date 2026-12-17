// list — 5 000 000 integers added to an ArrayList, sorted, folded into a checksum.
import java.util.ArrayList;
import java.util.Collections;

public class Main {
    public static void main(String[] args) {
        final int n = 5000000;
        ArrayList<Integer> xs = new ArrayList<>();
        long x = 42;
        for (int i = 0; i < n; i++) {
            x = x * 48271 % 2147483647;
            xs.add((int) (x % 1000000));
        }
        Collections.sort(xs);
        long c = 0;
        for (int v : xs) {
            c = (c * 31 + v) % 1000000007;
        }
        System.out.println("list n=" + n + " checksum=" + c);
    }
}
