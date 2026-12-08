import java.nio.file.*;
import java.io.*;
import org.xhtmlrenderer.pdf.ITextRenderer;
/** Validation harness: renders case files with a local Flying Saucer build.
 *  FS_FONT=path.ttf registers one regular-only font and maps 'Arial Unicode MS' to it (no bold face, like AUM);
 *  FS_FONT_FAMILY is that font's family name (default DejaVu Sans). Use a font with CJK or Devanagari for
 *  ideas/idea02 and idea03.
 *  FS_TAGGED=1 calls setTagged(true) where the build has it. */
public class Render {
  public static void main(String[] a) throws Exception {
    String assets = Paths.get(a[0]).toUri().toString().replaceAll("/$", "");
    String font = System.getenv("FS_FONT");
    for (int i = 1; i + 1 < a.length; i += 2) {
      try {
        String html = new String(Files.readAllBytes(Paths.get(a[i])), "UTF-8");
        html = html.replaceFirst("(?s)\\A\\s*<!--topdfcanary.*?-->\\s*", "").replace("{{ASSETS}}", assets);
        ITextRenderer r = new ITextRenderer();
        if (font != null) {
          r.getFontResolver().addFont(font, "Identity-H", true);
          String fam = System.getenv("FS_FONT_FAMILY");
          html = html.replace("Arial Unicode MS", fam == null ? "DejaVu Sans" : fam);
        }
        if ("1".equals(System.getenv("FS_TAGGED"))) {
          try { r.getClass().getMethod("setTagged", boolean.class).invoke(r, true); } catch (NoSuchMethodException e) { }
        }
        r.setDocumentFromString(html);
        r.layout();
        try (OutputStream os = new FileOutputStream(a[i + 1])) { r.createPDF(os); }
        System.out.println("ok " + a[i]);
      } catch (Throwable t) { System.out.println("ERR " + a[i] + " " + t); }
    }
  }
}
