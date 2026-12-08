/**
 * Builds large or systematic markup inside the org, so stress cases are not limited by
 * request size and the runner does not have to ship megabytes of HTML.
 * Add a generator: add a branch to generate() and its name to names().
 * Numeric parameters are checked against generous ceilings (well above the size-limit ladder), so a
 * typo cannot tie the org up; a value outside them is an error, never silently reduced.
 */
public with sharing class ToPdfCanaryGenerators {

    public static List<String> names() {
        return new List<String>{
            'LargeTable', 'ManyPages', 'LongParagraphs', 'DeepNesting',
            'ManyImages', 'UnbreakableString', 'CharacterSweep', 'RawText',
            'SizeLadder', 'BigImages'
        };
    }

    /** Every parameter any generator reads (snake_case, like the rest of a case file). */
    public static final Set<String> KNOWN_PARAMS = new Set<String>{
        'rows', 'cols', 'repeat_header', 'pages', 'paragraphs', 'depth', 'tag', 'count', 'file',
        'length', 'start', 'end', 'font_family', 'per_row', 'text', 'chars'
    };

    public static String generate(String name, Map<String, Object> params) {
        if (params == null) {
            params = new Map<String, Object>();
        }
        for (String key : params.keySet()) {
            if (!KNOWN_PARAMS.contains(key)) { // a typo or an old name would otherwise fall back to the default
                throw new GeneratorException('Unknown generator parameter: ' + key);
            }
        }
        switch on name {
            when 'LargeTable' {
                return largeTable(intParam(params, 'rows', 1000, 100000), intParam(params, 'cols', 6, 100),
                    boolParam(params, 'repeat_header', true));
            }
            when 'ManyPages' {
                return manyPages(intParam(params, 'pages', 100, 20000));
            }
            when 'LongParagraphs' {
                return longParagraphs(intParam(params, 'paragraphs', 500, 50000));
            }
            when 'DeepNesting' {
                return deepNesting(intParam(params, 'depth', 200, 5000), tagParam(params, 'tag', 'div'));
            }
            when 'ManyImages' {
                return manyImages(intParam(params, 'count', 50, 1000), strParam(params, 'file', 'sample.png'));
            }
            when 'UnbreakableString' {
                return unbreakable(intParam(params, 'length', 5000, 5000000));
            }
            when 'CharacterSweep' {
                Integer startCp = intParam(params, 'start', 32, 1114111);
                Integer endCp = intParam(params, 'end', 591, 1114111);
                Integer perRow = intParam(params, 'per_row', 16, 256);
                if (perRow < 1 || endCp < startCp || endCp - startCp > 65536) {
                    throw new GeneratorException('CharacterSweep: per_row must be >= 1, end >= start, and the range at most 65536 code points');
                }
                return characterSweep(startCp, endCp,
                    strParam(params, 'font_family', 'Arial Unicode MS'), perRow);
            }
            when 'RawText' {
                return strParam(params, 'text', '');
            }
            when 'SizeLadder' {
                return sizeLadder(intParam(params, 'chars', 1000000, 20000000));
            }
            when 'BigImages' {
                return bigImages(intParam(params, 'count', 2, 100));
            }
            when else {
                throw new GeneratorException('Unknown generator: ' + name);
            }
        }
    }

    public class GeneratorException extends Exception {}

    // ---- helpers -------------------------------------------------------------------------

    private static Integer intParam(Map<String, Object> p, String key, Integer dflt, Integer max) {
        Object v = p.get(key);
        Integer n = v == null ? dflt : Integer.valueOf(String.valueOf(v));
        if (n < 0 || n > max) {
            throw new GeneratorException('Parameter ' + key + ' = ' + n + ' is outside 0..' + max);
        }
        return n;
    }

    /** An element name, checked so it cannot break out of the markup. */
    private static String tagParam(Map<String, Object> p, String key, String dflt) {
        String tag = strParam(p, key, dflt);
        if (!Pattern.matches('[A-Za-z][A-Za-z0-9]{0,30}', tag)) {
            throw new GeneratorException('Parameter ' + key + ' must be an element name, got: ' + tag);
        }
        return tag;
    }

    private static Boolean boolParam(Map<String, Object> p, String key, Boolean dflt) {
        Object v = p.get(key);
        return v == null ? dflt : Boolean.valueOf(String.valueOf(v));
    }

    private static String strParam(Map<String, Object> p, String key, String dflt) {
        Object v = p.get(key);
        return v == null ? dflt : String.valueOf(v);
    }

    private static String wrap(String css, String body) {
        return '<html><head><style>@page { size: letter; margin: 0.75in; } '
            + 'body { font-family: sans-serif; font-size: 10pt; } ' + css
            + '</style></head><body>' + body + '</body></html>';
    }

    // ---- generators ----------------------------------------------------------------------

    private static String largeTable(Integer rows, Integer cols, Boolean repeatHeader) {
        List<String> parts = new List<String>();
        parts.add('<table><thead><tr>');
        for (Integer c = 0; c < cols; c++) {
            parts.add('<th>Col ' + c + '</th>');
        }
        parts.add('</tr></thead><tbody>');
        for (Integer r = 0; r < rows; r++) {
            parts.add('<tr>');
            for (Integer c = 0; c < cols; c++) {
                parts.add('<td>R' + r + 'C' + c + '</td>');
            }
            parts.add('</tr>');
        }
        parts.add('</tbody></table>');
        String css = 'table { width: 100%; border-collapse: collapse; } '
            + 'td, th { border: 1px solid #999; padding: 2px; } th { background: #ddd; } '
            + 'tr { page-break-inside: avoid; } '
            + (repeatHeader ? 'table { -fs-table-paginate: paginate; } thead { display: table-header-group; }' : '');
        return wrap(css, String.join(parts, ''));
    }

    private static String manyPages(Integer pages) {
        List<String> parts = new List<String>();
        for (Integer i = 1; i <= pages; i++) {
            parts.add('<div class="pg"><h1>Page ' + i + ' of ' + pages + '</h1></div>');
        }
        String css = '.pg { page-break-after: always; } .pg:last-child { page-break-after: auto; } '
            + '@page { @bottom-center { content: "Page " counter(page) " / " counter(pages); } }';
        return wrap(css, String.join(parts, ''));
    }

    private static String longParagraphs(Integer count) {
        String lorem = 'Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor '
            + 'incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud '
            + 'exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. ';
        List<String> parts = new List<String>();
        for (Integer i = 0; i < count; i++) {
            parts.add('<p>' + i + '. ' + lorem + lorem + '</p>');
        }
        return wrap('p { text-align: justify; }', String.join(parts, ''));
    }

    private static String deepNesting(Integer depth, String tag) {
        String open = '<' + tag + ' class="n">';
        String close = '</' + tag + '>';
        if (tag == 'table') {
            open = '<table class="n"><tr><td>';
            close = '</td></tr></table>';
        }
        return wrap('.n { margin-left: 1px; border-left: 1px solid #ccc; }',
            open.repeat(depth) + 'Depth ' + depth + close.repeat(depth));
    }

    private static String manyImages(Integer count, String file) {
        List<String> parts = new List<String>();
        for (Integer i = 0; i < count; i++) {
            parts.add('<img src="{{ASSETS}}/' + file.escapeHtml4() + '" width="48" height="48"/>');
        }
        return wrap('img { margin: 2px; }', String.join(parts, ''));
    }

    /**
     * Markup of about `chars` characters (plain paragraphs, 1000 characters each), to find where
     * input size stops rendering: Apex heap first, or the documented 15 MB Visualforce limit.
     */
    private static String sizeLadder(Integer chars) {
        String para = '<p>' + 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. '.repeat(17) + 'LADDER</p>';
        String head = wrap('p { margin: 0 0 2pt 0; font-size: 7pt; }', '');
        Integer n = Math.max(1, (chars - head.length()) / para.length());
        return wrap('p { margin: 0 0 2pt 0; font-size: 7pt; }', 'LADDERSTART' + para.repeat(n) + 'LADDEREND');
    }

    /**
     * `count` references to the ~4 MB noise JPEG in static resource ToPdfCanaryBigImage. Each URL gets
     * its own query string so the renderer cannot reuse one decoded image; the documented cap is
     * 30 MB of images per PDF.
     */
    private static String bigImages(Integer count) {
        List<String> parts = new List<String>();
        for (Integer i = 0; i < count; i++) {
            parts.add('<img src="{{BIGIMG}}?n=' + i + '" style="width:3in;height:3in"/> BIGIMG' + i + ' ');
        }
        return wrap('img { display: block; margin: 4pt 0; }', String.join(parts, ''));
    }

    private static String unbreakable(Integer length) {
        return wrap('', '<p>Start</p><p>' + 'x'.repeat(length) + '</p><p>End</p>');
    }

    private static String characterSweep(Integer startCp, Integer endCp, String fontFamily, Integer perRow) {
        List<String> parts = new List<String>();
        parts.add('<h2>U+' + hex(startCp) + ' .. U+' + hex(endCp) + ' in ' + fontFamily.escapeHtml4() + '</h2>');
        parts.add('<table>');
        for (Integer rowStart = startCp; rowStart <= endCp; rowStart += perRow) {
            parts.add('<tr><th>' + hex(rowStart) + '</th>');
            for (Integer cp = rowStart; cp < rowStart + perRow && cp <= endCp; cp++) {
                Boolean printable = !(cp < 32 || (cp >= 127 && cp < 160) || (cp >= 55296 && cp <= 57343));
                String ch = printable ? String.fromCharArray(new List<Integer>{ cp }).escapeHtml4() : '';
                parts.add('<td>' + ch + '</td>');
            }
            parts.add('</tr>');
        }
        parts.add('</table>');
        String css = 'body { font-family: "' + fontFamily.replace('"', '') + '"; } '
            + 'table { border-collapse: collapse; } td, th { border: 1px solid #bbb; width: 22px; '
            + 'height: 20px; text-align: center; font-size: 11pt; } th { font-family: monospace; font-size: 7pt; width: 40px; }';
        return wrap(css, String.join(parts, ''));
    }

    private static String hex(Integer cp) {
        List<String> digits = new List<String>{ '0','1','2','3','4','5','6','7','8','9','A','B','C','D','E','F' };
        String s = '';
        Integer v = cp;
        do {
            s = digits[Math.mod(v, 16)] + s;
            v = v / 16;
        } while (v > 0);
        return s.leftPad(4, '0');
    }
}
