// words — 400 texts of 2 000 lines of 10 words, counted by 4 threads.
//
// The main thread sends the number of each text on a queue of 16 places. A worker takes a number,
// builds that text by appending, splits it into lines and words and counts them in a map of its
// own; when the queue is closed it adds its map to the shared one, under a lock.
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;

public class Main {
    // A queue of the standard library is not closed: this number tells a worker to stop.
    static final int CLOSED = -1;

    static String buildText(int index) {
        StringBuilder sb = new StringBuilder();
        long x = index + 1;
        for (int line = 0; line < 2000; line++) {
            for (int w = 0; w < 10; w++) {
                x = x * 48271 % 2147483647;
                if (w > 0) {
                    sb.append(' ');
                }
                sb.append('w').append(x % 200000);
            }
            sb.append('\n');
        }
        return sb.toString();
    }

    static void countText(String text, HashMap<String, Integer> counts) {
        for (String line : text.split("\n")) {
            if (line.isEmpty()) {
                continue;
            }
            for (String word : line.split(" ")) {
                counts.merge(word, 1, Integer::sum);
            }
        }
    }

    public static void main(String[] args) throws InterruptedException {
        final int texts = 400;
        final int workers = 4;
        ArrayBlockingQueue<Integer> jobs = new ArrayBlockingQueue<>(16);
        HashMap<String, Integer> total = new HashMap<>();

        Thread[] group = new Thread[workers];
        for (int t = 0; t < workers; t++) {
            group[t] = new Thread(() -> {
                HashMap<String, Integer> counts = new HashMap<>();
                try {
                    for (int index = jobs.take(); index != CLOSED; index = jobs.take()) {
                        countText(buildText(index), counts);
                    }
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                }
                synchronized (total) {
                    for (Map.Entry<String, Integer> e : counts.entrySet()) {
                        total.merge(e.getKey(), e.getValue(), Integer::sum);
                    }
                }
            });
            group[t].start();
        }
        for (int i = 0; i < texts; i++) {
            jobs.put(i);
        }
        for (int t = 0; t < workers; t++) {
            jobs.put(CLOSED);
        }
        for (Thread t : group) {
            t.join();
        }

        long words = 0;
        long squares = 0;
        for (int v : total.values()) {
            words += v;
            squares += (long) v * v;
        }
        System.out.println("words texts=" + texts + " words=" + words + " distinct=" + total.size()
                + " squares=" + squares);
    }
}
