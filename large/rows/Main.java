// rows — the One Billion Row Challenge at 20 000 000 rows: a text file of lines
// `<station>;<temperature>` read by 4 threads, and for each station its lowest, mean and highest
// temperature, printed in the order of the names.
//
// The file is cut in 4 parts of the same size. A thread opens the file, moves to its part and
// reads the lines that start in it, keeping the figures of each station in a map of its own; at
// the end it adds them to the shared map, under a lock. A temperature has one decimal: it is
// kept in tenths, as an integer, so every language computes the same mean.
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static final class Stats {
        int min;
        int max;
        long sum;
        int count;

        Stats(int tenths) {
            min = tenths;
            max = tenths;
            sum = tenths;
            count = 1;
        }
    }

    // "-12.3" is -123.
    static int parseTenths(String line, int at) {
        int i = at;
        boolean negative = false;
        if (line.charAt(i) == '-') {
            negative = true;
            i++;
        }
        int value = 0;
        for (; i < line.length(); i++) {
            char c = line.charAt(i);
            if (c != '.') {
                value = value * 10 + (c - '0');
            }
        }
        return negative ? -value : value;
    }

    // -123 is "-12.3".
    static String formatTenths(long tenths) {
        long v = Math.abs(tenths);
        return (tenths < 0 ? "-" : "") + (v / 10) + "." + (v % 10);
    }

    // The lines of the file that start in [start, end), added to stats. The file holds ASCII
    // alone: a character is a byte.
    static void readPart(String path, long start, long end, HashMap<String, Stats> stats) throws IOException {
        try (FileInputStream in = new FileInputStream(path)) {
            long pos = start;
            if (start > 0) {
                in.getChannel().position(start - 1);
            }
            BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.US_ASCII), 1 << 20);
            if (start > 0) {
                // The line that holds the byte before start belongs to the part before.
                String line = reader.readLine();
                pos = start - 1 + line.length() + 1;
            }
            while (pos < end) {
                String line = reader.readLine();
                if (line == null) {
                    break;
                }
                pos += line.length() + 1;
                int semi = line.indexOf(';');
                String name = line.substring(0, semi);
                int tenths = parseTenths(line, semi + 1);
                Stats s = stats.get(name);
                if (s != null) {
                    s.min = Math.min(s.min, tenths);
                    s.max = Math.max(s.max, tenths);
                    s.sum += tenths;
                    s.count++;
                } else {
                    stats.put(name, new Stats(tenths));
                }
            }
        }
    }

    public static void main(String[] args) throws InterruptedException {
        final String path = args[0];
        final int workers = 4;
        final long size = new File(path).length();
        HashMap<String, Stats> total = new HashMap<>();

        Thread[] group = new Thread[workers];
        for (int t = 0; t < workers; t++) {
            final long start = size * t / workers;
            final long end = size * (t + 1) / workers;
            group[t] = new Thread(() -> {
                HashMap<String, Stats> stats = new HashMap<>();
                try {
                    readPart(path, start, end, stats);
                } catch (IOException e) {
                    throw new RuntimeException(e);
                }
                synchronized (total) {
                    for (Map.Entry<String, Stats> e : stats.entrySet()) {
                        Stats part = e.getValue();
                        Stats s = total.get(e.getKey());
                        if (s != null) {
                            s.min = Math.min(s.min, part.min);
                            s.max = Math.max(s.max, part.max);
                            s.sum += part.sum;
                            s.count += part.count;
                        } else {
                            total.put(e.getKey(), part);
                        }
                    }
                }
            });
            group[t].start();
        }
        for (Thread t : group) {
            t.join();
        }

        StringBuilder out = new StringBuilder("{");
        for (Map.Entry<String, Stats> e : new TreeMap<>(total).entrySet()) {
            Stats s = e.getValue();
            // The mean, rounded to the nearest tenth, a half upwards: floor((2 sum + count) / (2 count)).
            long mean = Math.floorDiv(2 * s.sum + s.count, 2L * s.count);
            if (out.length() > 1) {
                out.append(", ");
            }
            out.append(e.getKey()).append('=').append(formatTenths(s.min)).append('/')
                    .append(formatTenths(mean)).append('/').append(formatTenths(s.max));
        }
        out.append('}');
        System.out.println(out);
    }
}
