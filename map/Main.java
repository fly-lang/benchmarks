// map — 2 000 000 words counted in a HashMap.
import java.util.HashMap;

public class Main {
    public static void main(String[] args) {
        final int n = 2000000;
        HashMap<String, Integer> counts = new HashMap<>();
        long x = 42;
        for (int i = 0; i < n; i++) {
            x = x * 48271 % 2147483647;
            String word = "w" + (x % 100000);
            counts.merge(word, 1, Integer::sum);
        }
        long squares = 0;
        for (int v : counts.values()) {
            squares += (long) v * v;
        }
        System.out.println("map words=" + n + " distinct=" + counts.size() + " squares=" + squares);
    }
}
