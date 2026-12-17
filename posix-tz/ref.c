/* Reference: glibc tzset/localtime_r. Reads one TZ string per line (from argv[1]); for each, sets TZ (TZDIR must
 * point to an empty directory so that glibc does not load a file of that name), finds every transition in the years
 * of YEARS by an hourly scan refined to the second, and prints one JSON line:
 * {"inst":[...],"res":[[gmtoff,isdst,"abbr"],...]} for the instants: every 6 hours UTC of each year, plus t-1 and t
 * for each transition t. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static const int YEARS[] = {2026, 2027, 2028, 2038, 2100};
static long long ystart(int y) { struct tm t = {0}; t.tm_year = y - 1900; t.tm_mday = 1; return (long long)timegm(&t); }
static void key(long long s, long *off, int *dst, char *ab) {
  time_t t = (time_t)s; struct tm m; localtime_r(&t, &m); *off = m.tm_gmtoff; *dst = m.tm_isdst > 0;
  snprintf(ab, 64, "%s", m.tm_zone ? m.tm_zone : "");
}
static int same(long long a, long long b) { long o1, o2; int d1, d2; char x[64], y[64]; key(a, &o1, &d1, x); key(b, &o2, &d2, y); return o1 == o2 && d1 == d2 && !strcmp(x, y); }
static int cmpll(const void *a, const void *b) { long long x = *(const long long *)a, y = *(const long long *)b; return x < y ? -1 : x > y; }
static void jstr(const char *s) { putchar('"'); for (; *s; s++) { unsigned char c = *s; if (c == '"' || c == '\\') printf("\\%c", c); else if (c < 32 || c > 126) printf("\\u%04x", c); else putchar(c); } putchar('"'); }
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "r"); char line[4096];
  static long long inst[200000];
  while (fgets(line, sizeof line, f)) {
    line[strcspn(line, "\n")] = 0;
    setenv("TZ", line, 1); tzset();
    int n = 0;
    for (unsigned yi = 0; yi < sizeof YEARS / sizeof *YEARS; yi++) {
      long long a = ystart(YEARS[yi]), b = ystart(YEARS[yi] + 1);
      for (long long s = a; s < b; s += 6 * 3600) inst[n++] = s;
      for (long long s = a; s < b; s += 3600) {
        if (!same(s, s + 3600)) {            /* a change inside (s, s+3600]: bisect to the second */
          long long lo = s, hi = s + 3600;
          while (hi - lo > 1) { long long mid = (lo + hi) / 2; if (same(lo, mid)) lo = mid; else hi = mid; }
          inst[n++] = hi - 1; inst[n++] = hi;
        }
      }
    }
    qsort(inst, n, sizeof *inst, cmpll);
    int m = 0; for (int i = 0; i < n; i++) if (m == 0 || inst[m - 1] != inst[i]) inst[m++] = inst[i];
    printf("{\"inst\":[");
    for (int i = 0; i < m; i++) printf(i ? ",%lld" : "%lld", inst[i]);
    printf("],\"res\":[");
    for (int i = 0; i < m; i++) { long o; int d; char ab[64]; key(inst[i], &o, &d, ab); printf(i ? ",[%ld,%d," : "[%ld,%d,", o, d); jstr(ab); putchar(']'); }
    printf("]}\n");
  }
  return 0;
}
