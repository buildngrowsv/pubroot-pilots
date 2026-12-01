// JSch adapter, one lookup per call. Usage: java -cp build:lib/jsch-2.28.8.jar One CONFIG HOST -> JSON {status, values}.
// com.jcraft.jsch.OpenSSHConfig.parseFile(CONFIG).getConfig(HOST): getHostname, getUser, getPort, getValue, getValues.
import com.jcraft.jsch.ConfigRepository;
import com.jcraft.jsch.OpenSSHConfig;
public class One {
    static final String[] KEYS = {"HostName", "User", "Port", "IdentityFile", "ProxyJump", "ProxyCommand", "ForwardAgent",
        "Compression", "IdentitiesOnly", "StrictHostKeyChecking", "ServerAliveInterval", "ServerAliveCountMax",
        "ConnectTimeout", "SendEnv", "LocalForward"};
    static String q(String s) {
        StringBuilder b = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 0x20) b.append(String.format("\\u%04x", (int) c));
            else b.append(c);
        }
        return b.append('"').toString();
    }
    public static void main(String[] a) {
        StringBuilder v = new StringBuilder("{");
        try {
            ConfigRepository.Config c = OpenSSHConfig.parseFile(a[0]).getConfig(a[1]);
            boolean first = true;
            for (String k : KEYS) {
                String val;
                if (k.equals("HostName")) { String h = c.getHostname(); val = h == null ? "null" : q(h); }
                else if (k.equals("User")) { String u = c.getUser(); val = u == null ? "null" : q(u); }
                else if (k.equals("Port")) { int p = c.getPort(); val = p < 0 ? "null" : q(Integer.toString(p)); }
                else if (k.equals("IdentityFile") || k.equals("SendEnv") || k.equals("LocalForward")) {
                    String[] vs = c.getValues(k);
                    if (vs == null || vs.length == 0) val = "null";
                    else { StringBuilder s = new StringBuilder("["); for (int i = 0; i < vs.length; i++) { if (i > 0) s.append(","); s.append(q(vs[i])); } val = s.append("]").toString(); }
                } else { String x = c.getValue(k); val = x == null ? "null" : q(x); }
                if (!first) v.append(","); first = false;
                v.append(q(k.toLowerCase())).append(":").append(val);
            }
            System.out.println("{\"status\":\"ok\",\"values\":" + v.append("}") + "}");
        } catch (Throwable t) {
            System.out.println("{\"status\":" + q("ERR: " + t.getClass().getSimpleName() + ": " + String.valueOf(t.getMessage())) + ",\"values\":{}}");
        }
    }
}
