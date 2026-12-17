// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
public class Main {
    public static void main(String[] args) {
        final int n = 1000000;
        StringBuilder sb = new StringBuilder();
        long x = 42;
        for (int i = 0; i < n; i++) {
            x = x * 48271 % 2147483647;
            sb.append(i).append(',').append(x % 1000000).append('\n');
        }
        String text = sb.toString();
        int count = 0;
        long sum = 0;
        for (String line : text.split("\n")) {
            if (line.isEmpty()) {
                continue;
            }
            int comma = line.indexOf(',');
            long index = Long.parseLong(line.substring(0, comma));
            if (index != count) {
                System.err.println("line " + count + " reads " + index);
                System.exit(1);
            }
            sum += Long.parseLong(line.substring(comma + 1));
            count++;
        }
        System.out.println("strings bytes=" + text.length() + " lines=" + count + " sum=" + sum);
    }
}
