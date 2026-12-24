import csv
from io import StringIO

def export(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=['device_id', 'status', 'name'])
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()
