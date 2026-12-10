"""Build a simple English PDF from the actual saved outputs, never invented results."""
import html
import json
from pathlib import Path
import sqlite3
import textwrap
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image, Preformatted

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORT = ROOT / "report"
INK = colors.HexColor("#16324f")
TEAL = colors.HexColor("#16898b")
PALE = colors.HexColor("#edf5f6")
WIDTH = A4[0] - 96


def read(name):
    return json.loads((RESULTS / f"{name}.json").read_text())


def build():
    source, collected, sent, received, validation, cleaned, db, eda, verified, negative = [read(n) for n in
        ["snapshot_source", "collection", "producer", "consumer", "validation", "cleaning", "database", "analysis", "verification", "negative_tests"]]
    if verified["passed"] != verified["total"] or verified["run_id"] != collected["run_id"]:
        raise ValueError("A complete successful run is required before generating the report")
    evidence = REPORT / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    execution = (RESULTS / "execution.txt").read_text()
    checks_html = "".join(f"<tr><td>{html.escape(k)}</td><td>{'PASS' if v else 'FAIL'}</td></tr>" for k, v in verified["checks"].items())
    evidence_html = f'''<!doctype html><meta charset="utf-8"><title>Nurbolat | Recorded pipeline evidence</title>
<style>body{{margin:0;background:#eef3f7;color:#16324f;font:16px -apple-system,Arial,sans-serif}}main{{max-width:1100px;margin:30px auto;padding:30px;background:white;border-radius:16px}}h1{{font-size:30px}}.label{{color:#16898b;font-weight:700}}pre{{background:#102639;color:#e7f6f7;padding:24px;line-height:1.8;font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:10px}}table{{border-collapse:collapse;width:100%}}td{{padding:9px;border-bottom:1px solid #dae4eb}}small{{color:#536579}}</style>
<main><div class="label">SIS 2 · Tursyn Nurbolat · Individual project</div><h1>Recorded pipeline execution</h1>
<p>USGS → real Kafka → Pandera → pandas / NumPy → SQLite → EDA</p>
<small>Source: results/execution.txt. Run ID: {html.escape(collected['run_id'])}</small>
<pre>{html.escape(execution)}</pre><h2>Verification: {verified['passed']}/{verified['total']}</h2><table>{checks_html}</table>
<p><small>This view displays saved execution output. It does not run or simulate the Broker.</small></p></main>'''
    (evidence / "index.html").write_text(evidence_html, encoding="utf-8")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleN", fontName="Helvetica-Bold", fontSize=29, leading=35, textColor=INK, spaceAfter=18))
    styles.add(ParagraphStyle(name="SubN", fontSize=14, leading=21, textColor=TEAL, spaceAfter=14))
    styles.add(ParagraphStyle(name="BodyN", fontSize=10, leading=15, spaceAfter=9, textColor=INK))
    styles.add(ParagraphStyle(name="SmallN", fontSize=8, leading=11, spaceAfter=6, textColor=INK))
    styles.add(ParagraphStyle(name="HeadN", fontName="Helvetica-Bold", fontSize=19, leading=24, textColor=INK, spaceAfter=15))
    styles.add(ParagraphStyle(name="CodeN", fontName="Courier", fontSize=7.1, leading=10, backColor=PALE, borderPadding=8, spaceAfter=10))
    styles.add(ParagraphStyle(name="CaptionN", fontSize=8.5, leading=12, textColor=TEAL, spaceAfter=10))
    story = []

    def p(text, style="BodyN"):
        story.append(Paragraph(escape(str(text)), styles[style]))

    def h(text):
        p(text, "HeadN")

    def new(text):
        story.append(PageBreak()); h(text)

    def code(text):
        lines = []
        for line in text.splitlines():
            lines.extend(textwrap.wrap(line, width=108, replace_whitespace=False,
                                      drop_whitespace=False, break_long_words=False, break_on_hyphens=False) or [""])
        story.append(Preformatted("\n".join(lines), styles["CodeN"]))

    def table(rows, widths=None):
        cells = [[Paragraph(escape(str(c)), styles["SmallN"]) for c in row] for row in rows]
        t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), PALE), ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("LINEBELOW",(0,0),(-1,0),0.7,TEAL), ("LINEBELOW",(0,1),(-1,-1),0.3,colors.HexColor("#d8e3e8")),
            ("LEFTPADDING",(0,0),(-1,-1),7), ("RIGHTPADDING",(0,0),(-1,-1),7),
            ("TOPPADDING",(0,0),(-1,-1),6), ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
        story.append(t); story.append(Spacer(1,12))

    def figure(name, caption, width=WIDTH):
        from PIL import Image as PILImage
        path = ROOT / "figures" / name
        with PILImage.open(path) as image:
            w, ht = image.size
        story.append(Image(str(path), width=width, height=width*ht/w))
        p(caption, "CaptionN")

    # Title page.
    p("DATA COLLECTION & PREPARATION", "SubN")
    story.append(Spacer(1,66))
    p("SIS 2\nEarthquake Data Pipeline", "TitleN")
    p("A small end-to-end project with USGS, Apache Kafka, Pandera and SQLite", "SubN")
    story.append(Spacer(1,30))
    table([["Project information", "Value"], ["Student", "Tursyn Nurbolat"],
           ["Team format", "Individual project - one student"],
           ["Dataset", "Worldwide M4.5+ earthquakes, January 2025"],
           ["Data collection date (UTC)", source["retrieved_utc"][:10]],
           ["Recorded run", collected["run_id"]]], [150, WIDTH-150])
    p(f"Verified result: {verified['counts']['stored']} events stored; {verified['passed']}/{verified['total']} pipeline checks passed.")
    p("This report describes actual saved outputs. The repository includes the original API response, source code, SQL, figures and exact reproduction commands.")

    new("1. Introduction and data source")
    p("The project studies the frequency, magnitude and depth of recorded earthquakes. The aim is to build and verify a complete data pipeline, then answer three simple questions: which magnitude group is most common, which January day has the most selected events, and how depth and magnitude are distributed.")
    p("The public USGS Earthquake Catalog API returns GeoJSON. One row represents one event. Event time is a date/time field; magnitude, depth and coordinates are numerical fields; magnitude method and review status are categorical fields. No API key is required.")
    code("GET https://earthquake.usgs.gov/fdsnws/event/1/query")
    table([["Parameter", "Value"]] + [[k,v] for k,v in source["parameters"].items()], [155, WIDTH-155])
    p(f"The saved response contains {collected['collected']} events. It is preserved without modification in data/original_response.geojson. The request URL, retrieval time and SHA-256 checksum are in results/snapshot_source.json.")
    p("Requests use a connection/read timeout and up to three attempts. HTTP failures, invalid JSON and unexpected response structure stop the stage. GeoJSON coordinates are longitude, latitude, depth; the code assigns these fields explicitly. Epoch milliseconds are converted to UTC, without changing measured values.")
    with sqlite3.connect(f"file:{ROOT / 'data/earthquakes.db'}?mode=ro", uri=True) as conn:
        samples = conn.execute("SELECT event_id,date,magnitude,depth_km FROM earthquakes ORDER BY time_utc LIMIT 3").fetchall()
    table([["Event ID", "Date (UTC)", "Magnitude", "Depth (km)"]] + samples, [145,120,100,WIDTH-365])
    p("The selection covers only M4.5+ events in January 2025. It is not a census of every earthquake and is not a forecasting dataset.")

    new("2. Pipeline architecture and Kafka")
    drawing = Drawing(WIDTH, 205)
    labels = ["1  USGS API", "2  Kafka Producer / Broker / Consumer", "3  Pandera validation", "4  pandas and NumPy", "5  SQLite table", "6  EDA and verification"]
    for i,label in enumerate(labels):
        y = 177-i*33
        drawing.add(Rect(20,y,WIDTH-40,27,fillColor=PALE,strokeColor=TEAL,strokeWidth=0.6,rx=4,ry=4))
        drawing.add(String(WIDTH/2,y+9,label,textAnchor="middle",fontName="Helvetica",fontSize=10,fillColor=INK))
        if i<5:
            drawing.add(Line(WIDTH/2,y,WIDTH/2,y-6,strokeColor=TEAL))
    story.append(drawing)
    p("Each stage reads the previous stage's saved output. Cleaning begins with the Consumer's validated records. EDA reads the final SQLite table. Three invalid demonstrations are kept separately and never added to production data.")
    table([["Kafka setting", "Recorded configuration"], ["Distribution", "Apache Kafka 3.9.1, KRaft mode, Java 17"],
        ["Broker", sent["broker"]], ["Topic", sent["topic"]], ["Partitions / replicas", "1 / 1"],
        ["Acknowledgements", "acks=all; wait for every send result"],
        ["Current offset range", f"{sent['first_offset']} to {sent['last_offset']}"],
        ["Serialization", "UTF-8 JSON envelope: run_id and record"]], [150,WIDTH-150])
    p("The local startup script can download Kafka from Apache and verify its SHA-512 checksum. This run reused the installed Kafka 3.9.1 distribution with separate Broker data in .runtime/. The optional Docker setup uses the same ports. The local Java setup was executed for this report; Docker was not tested on this machine.")

    new("3. Kafka execution evidence")
    p(f"The Producer received acknowledgements for {sent['published']} messages. The Consumer read {received['consumed']} messages from that run. It uses the recorded first offset, checks run_id, and terminates after the expected count. A 90-second deadline prevents waiting forever.")
    p("A SHA-256 checksum of the complete ordered record list is computed before sending and after consuming. Equal counts and equal content hashes demonstrate that the selected dataset was transmitted without content changes.")
    code("records_sha256 = " + sent["records_sha256"])
    shot = evidence / "execution_browser.jpg"
    if shot.exists():
        from PIL import Image as PILImage
        with PILImage.open(shot) as image:
            w, ht = image.size
        scale = min(WIDTH/w, 360/ht)
        story.append(Image(str(shot), width=w*scale, height=ht*scale))
        p("Figure 1. Actual browser screenshot of the evidence view, displaying saved pipeline execution output. The view does not simulate Kafka.", "CaptionN")
    else:
        code(execution)
        p("Recorded console output from results/execution.txt.", "CaptionN")
    p("Basic error handling covers connection failures, delivery failures, malformed JSON, incorrect run identifiers, timeouts and checksum mismatches. These conditions stop execution instead of reporting a partial transfer as successful.")
    p("Snapshot mode uses the unchanged saved API response for reproducibility. It still publishes and consumes every record through the actual running Broker; it is not a simulated stream.")

    new("4. Pandera validation")
    table([["Rule", "Reason"], ["Required columns, strict schema", "Reject a dataset with a missing or unexpected field"],
        ["ID string and allowed characters", "Keep a usable event key"], ["Real timestamp inside January 2025 UTC", "Reject impossible or out-of-period dates"],
        ["Magnitude: 4.5 to 10", "Respect the query and plausible magnitude bounds"],
        ["Depth: -10 to 800 km", "Detect implausible values while allowing shallow catalog estimates"],
        ["Latitude -90..90; longitude -180..180", "Check geographic coordinates"],
        ["Finite numerical values, no bool", "Reject NaN, infinity, strings and boolean values"],
        ["Allowed magnitude methods and status", "Check categorical values"],
        ["Missing restrictions", "Only optional place text may be missing"]], [210,WIDTH-210])
    p(f"Validation runs before cleaning. lazy=True collects row-level errors. Real data: {validation['valid']} valid and {validation['invalid']} invalid records. Invalid rows and their reasons are saved separately. Structural errors stop the run.")
    table([["Separate test", "Invalid value", "Result"], ["Magnitude", "-2", "Rejected"],
        ["Time", "2025-01-99T12:00:00.000Z", "Rejected"], ["Latitude", "150 degrees", "Rejected"]], [100,WIDTH-190,90])
    p(f"All {negative['rejected']}/{negative['created']} deliberately invalid records were detected. data/test_only/ contains the test inputs and Pandera failure cases. These rows are excluded from the final database.")
    code("valid, invalid, errors = split_valid(frame)\nvalid.to_csv(DATA / 'valid_data.csv', index=False)\ninvalid.to_csv(DATA / 'invalid_data.csv', index=False)")

    new("5. Cleaning and transformation")
    table([["Operation", "Purpose / actual result"],
        ["Missing-value check", f"Required numerical gaps are rejected. Missing place values filled: {cleaned['missing_places_filled']}"],
        ["Duplicate removal by event_id", f"Removed {cleaned['duplicates_removed']} duplicate events"],
        ["Type conversion", "Numerical columns to numbers; UTC time to datetime for date extraction"],
        ["Text standardization", "Trim and collapse place whitespace; upper-case magnitude method"],
        ["NumPy", "np.select for depth/magnitude groups; np.where for M6+ flag"],
        ["Two-condition filter", f"Magnitude >=5 AND depth <70 km: {cleaned['shallow_m5_events']} events"],
        ["GroupBy", "Count events; average magnitude and depth; maximum magnitude per depth group"],
        ["Pivot table", "Event counts by depth group and magnitude group"],
        ["Final dimensions", f"{cleaned['after']} rows, 14 columns, {cleaned['missing_after']} missing values"]], [160,WIDTH-160])
    p("The source does not need invented defects to demonstrate cleaning. Zero missing values or duplicates is reported honestly. Numeric measurements are never guessed. Optional missing place text can safely receive Unknown location.")
    code("frame['is_strong'] = np.where(frame['magnitude'] >= 6, 1, 0)\nselected = frame[(frame['magnitude'] >= 5) & (frame['depth_km'] < 70)]\nframe.pivot_table(index='depth_group', columns='magnitude_group',\n                  values='event_id', aggfunc='count', fill_value=0)")
    import csv
    with (RESULTS / "depth_magnitude_pivot.csv").open() as file:
        pivot = list(csv.reader(file))
    table(pivot, [WIDTH/4]*4)
    p("Depth bins are <70 km, 70 to <300 km, and >=300 km. Magnitude labels represent intervals [4.5,5), [5,6) and [6,10]. They are descriptive project groups.")

    new("6. SQLite storage and idempotency")
    p("SQLite is a file-based relational database. data/earthquakes.db contains the earthquakes table. An external database server is not required. The table has nine source columns and five derived columns; docs/data_dictionary.md documents each field.")
    code("CREATE TABLE IF NOT EXISTS earthquakes (\n    event_id TEXT PRIMARY KEY,\n    time_utc TEXT NOT NULL,\n    place TEXT NOT NULL,\n    magnitude REAL NOT NULL CHECK (magnitude BETWEEN 4.5 AND 10),\n    depth_km REAL NOT NULL CHECK (depth_km BETWEEN -10 AND 800),\n    ...\n);\nINSERT INTO earthquakes (...) VALUES (...)\nON CONFLICT(event_id) DO NOTHING;")
    p("The full executable schema is in sql/schema.sql. Inserts use bound parameters. The primary key prevents duplicate IDs; NOT NULL and CHECK protect required values. Each load is compared with every expected CSV value, not only a row count.")
    table([["Check", "Result"], ["Processed CSV rows", db["processed"]],
        ["After first load", db["after_first_load"]], ["After second load", db["after_second_load"]],
        ["Rows added by second load", db["added_second_load"]], ["Unique IDs", db["unique_ids"]],
        ["Every stored value equals cleaned CSV", db["all_values_match"]], ["PRAGMA integrity_check", db["integrity_check"]]], [280,WIDTH-280])
    p("First and second content SHA-256 checksums are identical:")
    code(db["first_content_sha256"])
    code("SELECT COUNT(*) FROM earthquakes;\nSELECT depth_group, COUNT(*) FROM earthquakes GROUP BY depth_group;\nSELECT event_id, COUNT(*) FROM earthquakes\nGROUP BY event_id HAVING COUNT(*) > 1;")
    p(f"The count query returns {db['after_second_load']}. The duplicate query returns no rows. SQL verification statements are saved in sql/verification.sql.")

    new("7. EDA: magnitude and daily frequency")
    figure("01_magnitude_groups.png", "Figure 2. Event counts by reported magnitude interval.", width=WIDTH-15)
    p("Counts: " + "; ".join(f"{k}: {v}" for k,v in eda["magnitude_counts"].items()) + ". Smaller selected magnitudes are more frequent in this sample. The query threshold excludes magnitudes below 4.5.")
    figure("02_daily_counts.png", "Figure 3. Daily counts in UTC, including zero-count days if present.", width=WIDTH-15)
    p(f"The busiest date is {eda['busiest_date']}, with {eda['busiest_day_events']} selected events. Counts vary during the month. This short observation cannot establish a long-term trend or prove the cause of the variation.")

    new("8. EDA: depth and magnitude")
    figure("03_depth_magnitude.png", "Figure 4. Each point is one event; colour marks the depth group.")
    p("Depth-group counts: " + "; ".join(f"{k}: {v}" for k,v in eda["depth_counts"].items()) + ". The plot shows where the selected observations lie; depth alone is not a measure of surface damage.")
    table([["Statistic", "Value"], ["Dimensions", f"{eda['rows']} rows x {eda['columns']} columns"],
        ["Mean magnitude", f"{eda['mean_magnitude']:.3f}"], ["Median depth", f"{eda['median_depth_km']:.3f} km"],
        ["Pearson depth/magnitude correlation", f"{eda['depth_magnitude_correlation']:.3f}"],
        ["Maximum reported magnitude", eda["strongest"]["magnitude"]],
        ["Strongest event ID / date", f"{eda['strongest']['event_id']} / {eda['strongest']['date']}"]], [290,WIDTH-290])
    p("Location of the highest-magnitude event: " + eda["strongest"]["place"] + ".")
    p("analysis.py reads SQLite directly. It saves descriptive_statistics.csv, data_types.csv, magnitude_types.csv and daily_counts.csv. The categorical analysis counts reported magnitude methods and depth groups. The correlation describes association in this selected month, not causation.")

    new("9. Pipeline testing and verification")
    table([["Stage", "Records"]] + [[k,v] for k,v in verified["counts"].items()], [280,WIDTH-280])
    p("Collected, published, consumed, valid, cleaned and stored counts agree. Invalid real rows and removed duplicates explain any legitimate reductions in other datasets. The three deliberate test rows are never included in these counts.")
    table([["Integrated check", "Result"]] + [[k.replace("_"," "), "PASS" if v else "FAIL"] for k,v in verified["checks"].items()], [WIDTH-60,60])
    p(f"Result: {verified['passed']}/{verified['total']} checks passed. The common run identifier is {verified['run_id']}.")
    unit = RESULTS / "unit_tests.txt"
    if unit.exists():
        tail = unit.read_text().splitlines()[-4:]
        code("\n".join(tail))
    p("Regression tests also check booleans and numeric strings, impossible/out-of-period dates, optional place text, missing required columns and non-finite numbers. Run: python -m unittest discover -s tests -v.")

    new("10. Conclusions and individual scope")
    p(f"The connected pipeline processed {eda['rows']} real USGS earthquake events and stored their cleaned values in SQLite. Kafka transmission was verified by counts and content hash. Pandera rejected all three deliberate invalid examples. Loading the same data twice added no duplicates and did not change stored values.")
    p(f"The largest magnitude group is {max(eda['magnitude_counts'], key=eda['magnitude_counts'].get)}. The busiest selected day is {eda['busiest_date']}. The plots describe the selected month and should not be used as earthquake predictions.")
    p("Technical challenges include translating nested GeoJSON, keeping UTC dates consistent, preventing old Kafka messages from entering a new run, and checking database contents after repeated loading. Explicit field mapping, offset ranges, run identifiers and content comparisons address these problems.")
    p("Limitations: one month, M4.5+ selection, several magnitude methods, historical catalog revisions, and a single-node learning Broker. There is no machine learning model and no attempt to predict earthquakes.")
    h("11. Individual responsibilities")
    p("Tursyn Nurbolat is the sole project owner. The individual scope covers API collection, Kafka Producer/Consumer, validation, cleaning, SQLite loading, EDA and documentation. The student should independently run, review and explain each module before defending the work.")
    h("12. Reproduction")
    code("# Terminal 1\npython scripts/start_kafka.py\n# Terminal 2 (same activated environment and project root)\npython main.py --snapshot\npython -m unittest discover -s tests -v\npython scripts/build_report.py")
    p("Install requirements.txt first. README.md gives setup, separate stage commands, SQL queries and expected outputs. requirements-lock.txt records package versions used for the verified execution.")

    new("13. References")
    for title,url in [
        ("USGS Earthquake Catalog API", "https://earthquake.usgs.gov/fdsnws/event/1/"),
        ("USGS GeoJSON field descriptions", "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php"),
        ("Apache Kafka 3.9 quick start", "https://kafka.apache.org/39/getting-started/quickstart/"),
        ("kafka-python documentation", "https://kafka-python.readthedocs.io/en/master/"),
        ("Pandera DataFrame schemas", "https://pandera.readthedocs.io/en/stable/dataframe_schemas.html"),
        ("pandas documentation", "https://pandas.pydata.org/docs/"),
        ("NumPy documentation", "https://numpy.org/doc/stable/"),
        ("Python sqlite3", "https://docs.python.org/3/library/sqlite3.html"),
        ("Matplotlib documentation", "https://matplotlib.org/stable/")]:
        p(title)
        story.append(Paragraph(f'<link href="{url}" color="#16898b">{escape(url)}</link>', styles["SmallN"]))
        story.append(Spacer(1,8))
    p("Data provenance", "SubN")
    p("Retrieved in UTC: " + source["retrieved_utc"])
    p("Original response SHA-256:")
    code(source["sha256"])
    p("The complete API request URL and parameters are in results/snapshot_source.json. The unmodified response is included for reproducible historical analysis.")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(TEAL); canvas.setLineWidth(0.6)
        canvas.line(48, A4[1]-38, A4[0]-48, A4[1]-38)
        canvas.setFont("Helvetica",8); canvas.setFillColor(INK)
        canvas.drawString(48,25,"SIS 2 | Earthquake data pipeline | Tursyn Nurbolat")
        canvas.drawRightString(A4[0]-48,25,str(doc.page))
        canvas.restoreState()

    SimpleDocTemplate(str(REPORT / "project_report.pdf"), pagesize=A4,
        leftMargin=48, rightMargin=48, topMargin=55, bottomMargin=48,
        title="SIS 2 - Earthquake Data Pipeline", author="Tursyn Nurbolat").build(story,onFirstPage=footer,onLaterPages=footer)
    print("Built report/project_report.pdf from the verified saved outputs")


if __name__ == "__main__":
    build()
