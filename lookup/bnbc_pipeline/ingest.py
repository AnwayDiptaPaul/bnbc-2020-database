"""Page-level loss-preserving extraction with explicit source identity and layout."""
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys


def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""):
            h.update(block)
    return h.hexdigest()


def dump(path,value):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n",
                          encoding="utf-8",newline="\n")


def lossless_clean(text):
    # Identity transform: preserve Unicode, numerals, whitespace and page markers.
    return text


def margin_reason(line,height):
    text=line["text"]
    if line["bbox"][1] >= height*.80 and re.match(r"^BNBC\s+2020(?:\s|$)",text):
        return "repeated_bnbc_footer"
    if line["bbox"][3] <= height*.12 and any("Sutonny" in f["font"] for f in line["fonts"]):
        return "gazette_header_font_and_position"
    return None


def extract_source(source,pdf_path,out):
    import pdfplumber
    pdf_path=Path(pdf_path);out=Path(out)
    expected=source["sha256"]
    if digest(pdf_path)!=expected:
        raise ValueError("source checksum mismatch: "+str(pdf_path))
    key=f"part-{source['part']:02d}" if source['part'] else "index"
    folder=out/"raw"/key
    folder.mkdir(parents=True)
    records=[]
    with pdfplumber.open(pdf_path) as pdf:
        if len(pdf.pages)!=source["pdf_page_count"]:
            raise ValueError("source page count mismatch")
        for number,page in enumerate(pdf.pages,1):
            # All source chars are retained separately, including chars omitted by line grouping.
            chars=page.chars
            raw_char_text="".join(c.get("text","") for c in chars)
            lines=[]
            for i,line in enumerate(page.extract_text_lines(return_chars=True),1):
                fonts=Counter((c.get("fontname",""),round(float(c.get("size",0)),5)) for c in line['chars'])
                runs=[]
                for c in line['chars']:
                    attr=(c.get('fontname',''),round(float(c.get('size',0)),5))
                    box=[round(float(c[k]),5) for k in ['x0','top','x1','bottom']]
                    if runs and (runs[-1]['font'],runs[-1]['size'])==attr:
                        runs[-1]['text']+=c.get('text','')
                        prev=runs[-1]['bbox'];runs[-1]['bbox']=[min(prev[0],box[0]),min(prev[1],box[1]),max(prev[2],box[2]),max(prev[3],box[3])]
                    else:runs.append({'text':c.get('text',''),'font':attr[0],'size':attr[1],'bbox':box})
                entry={'line':i,'text':line['text'],
                       'bbox':[round(float(line[k]),5) for k in ['x0','top','x1','bottom']],
                       'fonts':[{'font':f,'size':size,'characters':n} for (f,size),n in sorted(fonts.items())],
                       'font_runs':runs}
                entry['margin_candidate']=margin_reason(entry,page.height)
                lines.append(entry)
            raw_text="\n".join(line['text'] for line in lines)
            data={'schema_version':1,'part':source['part'],'source_id':source['source_id'],
                  'source_pdf':source['path'],'source_pdf_sha256':expected,'pdf_page':number,
                  'printed_page_label':None,'printed_page_status':'not_reviewed',
                  'width':float(page.width),'height':float(page.height),'rotation':int(page.rotation),
                  'coordinate_system':'pdf_points_top_left','raw_text':raw_text,
                  'raw_character_stream':raw_char_text,'clean_text':lossless_clean(raw_text),
                  'cleanup_transformations':[], 'lines':lines,
                  'page_disposition':'text_present' if chars else ('image_or_graphics_only' if page.images or page.curves else 'no_text_detected'),
                  'review_status':'unreviewed','extractor':{'pdfplumber':importlib.metadata.version('pdfplumber'),
                                                          'pdfminer.six':importlib.metadata.version('pdfminer.six')}}
            name=f"page-{number:04d}.json"
            dump(folder/name,data)
            records.append({'pdf_page':number,'path':f"raw/{key}/{name}",'sha256':digest(folder/name),
                            'characters':len(raw_text),'character_stream_length':len(raw_char_text),
                            'line_count':len(lines),'disposition':data['page_disposition']})
            if number%100==0: print(f"{key}: {number}/{len(pdf.pages)} pages",file=sys.stderr,flush=True)
            page.close()
    if digest(pdf_path)!=expected:
        raise ValueError("source changed during extraction")
    dump(folder/'pages.json',{'source_id':source['source_id'],'source_pdf_sha256':expected,'pages':records})
    print(f"{key}: {len(records)} pages extracted",file=sys.stderr,flush=True)
    return {'source_id':source['source_id'],'part':source['part'],'pages':records,'source_pdf_sha256':expected}


def reuse_source(source,cache,out):
    """Reuse only hash-checked, matching-source raw pages; never reuse segmentation."""
    import shutil
    cache=Path(cache);out=Path(out)
    key=f"part-{source['part']:02d}" if source['part'] else 'index'
    folder=cache/'raw'/key
    index=json.loads((folder/'pages.json').read_text(encoding='utf-8'))
    if index['source_id']!=source['source_id'] or index['source_pdf_sha256']!=source['sha256']:
        raise ValueError('raw cache/source identity mismatch')
    if len(index['pages'])!=source['pdf_page_count']:
        raise ValueError('raw cache page count mismatch')
    expected_pages=list(range(1,source['pdf_page_count']+1))
    if [r['pdf_page'] for r in index['pages']]!=expected_pages:
        raise ValueError('raw cache pages missing/repeated')
    for row in index['pages']:
        relative=Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts or relative.as_posix()!=f"raw/{key}/page-{row['pdf_page']:04d}.json":
            raise ValueError('unsafe raw cache path')
        path=cache/relative
        if not path.resolve().is_relative_to(cache.resolve()) or digest(path)!=row['sha256']:
            raise ValueError('raw cache hash/path mismatch')
        data=json.loads(path.read_text(encoding='utf-8'))
        if data['source_pdf_sha256']!=source['sha256'] or data['pdf_page']!=row['pdf_page']:
            raise ValueError('raw page provenance mismatch')
        target=out/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,target)
    dump(out/'raw'/key/'pages.json',index)
    return {'source_id':source['source_id'],'part':source['part'],'pages':index['pages'],'source_pdf_sha256':source['sha256']}
