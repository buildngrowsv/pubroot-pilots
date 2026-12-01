// Reference relations from org.apache.maven.artifact.versioning.ComparableVersion (the jar on the classpath).
// Reads "id<TAB>a<TAB>b" lines on stdin; prints "id<TAB>rel" where rel is <, =, > from compareTo, or ERR: <exception>.
// Also reports when compareTo and equals disagree ("=" from compareTo but equals false, or the reverse) as "INCONSISTENT".
import java.io.*;
import org.apache.maven.artifact.versioning.ComparableVersion;
public class Ref {
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        PrintWriter out = new PrintWriter(new OutputStreamWriter(System.out, "UTF-8"));
        String line;
        while ((line = in.readLine()) != null) {
            String[] p = line.split("\t", -1);
            String r;
            try {
                ComparableVersion a = new ComparableVersion(p[1]), b = new ComparableVersion(p[2]);
                int c = a.compareTo(b);
                r = c < 0 ? "<" : c > 0 ? ">" : "=";
                if ((c == 0) != a.equals(b)) r = "INCONSISTENT";
            } catch (Throwable t) { r = "ERR: " + t.getClass().getSimpleName(); }
            out.println(p[0] + "\t" + r);
        }
        out.flush();
    }
}
