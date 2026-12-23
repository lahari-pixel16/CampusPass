import csv
from io import BytesIO, StringIO
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4, landscape


def certificates(rows):
    stream = BytesIO()
    pdf = Canvas(stream,pagesize=landscape(A4))
    for r in rows:
        pdf.setStrokeColorRGB(.31,.27,.9)
        pdf.rect(24,24,794,547)
        pdf.setFillColorRGB(.22,.18,.66)
        for y,size,value in [(485,16,'CAMPUSPASS    /    ATTENDANCE'),(400,36,'Certificate of participation'),
                             (300,32,r.user.name),(244,15,'attended'),(192,26,r.event.title),
                             (110,14,r.event.start_time.strftime('%d %B %Y'))]:
            pdf.setFont('Helvetica-Bold',min(size,700*size/max(1,pdf.stringWidth(value,'Helvetica-Bold',size))))
            pdf.drawCentredString(421,y,value)
        pdf.showPage()
    pdf.save()
    stream.seek(0)
    return stream


def report(e,fmt):
    def safe(value):
        s = str(value or '')
        return "'"+s if s.lstrip().startswith(('=', '+', '-', '@')) else s

    rows = [['Roll','Name','Status','Checked in']]
    for r in e.registrations:
        rows.append([safe(r.user.roll_no),safe(r.user.name),r.status,
                     r.entry.scanned_at.strftime('%Y-%m-%d %H:%M') if r.entry else '-'])
    stream = BytesIO()
    if fmt=='csv':
        buf = StringIO()
        csv.writer(buf).writerows(rows)
        stream.write(buf.getvalue().encode('utf-8-sig'))
    elif fmt=='xlsx':
        book = Workbook()
        for row in rows:
            book.active.append(row)
        for column,width in zip('ABCD',[26,42,18,24]):
            book.active.column_dimensions[column].width = width
        book.save(stream)
    else:
        pdf = Canvas(stream,pagesize=A4)
        for index in range(1,max(2,len(rows)),36):
            pdf.drawString(36,795,e.title[:70])
            for i,row in enumerate([rows[0]]+rows[index:index+36]):
                for x,width,value in zip([36,145,345,440],[100,190,85,120],row):
                    pdf.setFont('Helvetica',min(10,10*width/max(1,pdf.stringWidth(value,'Helvetica',10))))
                    pdf.drawString(x,756-i*19,value)
            pdf.showPage()
        pdf.save()
    stream.seek(0)
    return stream
