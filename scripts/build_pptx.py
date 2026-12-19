"""Build a concise seven-slide FIN06 submission deck."""
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pathlib import Path
slides=[("Problem Statement","Mule accounts are recruited with easy-income offers. Funds move across institutions; no single bank sees the full ring."),("Proposed Solution","A federated lens combines privacy-preserving risk signals, protects legitimate hubs and explains flags for human review."),("Target Users","Bank fraud analysts · Regulators · Smaller banks without large fraud teams"),("Technical Approach","Seeded synthetic graph · behavioral reason codes · HMAC token prototype · cross-bank graph analysis · evaluation against synthetic ground truth. Metrics are generated live by the API; review before quoting."),("Market & Business Potential","Complementary to national mule-detection initiatives. Potential bank-consortium or analyst-tooling model; no market-size claims asserted."),("Scalability & Future Scope","PSI or secure aggregation · streaming graph features · calibrated graph learning · more institutions and governed data."),("If We Had More Time","Adversarial robustness · analyst feedback and appeals · larger independent evaluation · secure multi-party privacy.")]
r=Presentation();r.slide_width= Inches(13.333);r.slide_height= Inches(7.5)
for title,body in slides:
 s=r.slides.add_slide(r.slide_layouts[6]);bg=s.background.fill;bg.solid();bg.fore_color.rgb=RGBColor(7,11,20)
 for text,y,size,color in [("MULELENS  /  FIN06",.45,12,(34,211,238)),(title,1.4,34,(230,236,248)),(body,2.7,23,(166,180,203))]:
  box=s.shapes.add_textbox(Inches(.9), Inches(y), Inches(11.5), Inches(2.5));tf=box.text_frame;tf.word_wrap=True;p=tf.paragraphs[0];p.text=text;p.font.size=Pt(size);p.font.color.rgb=RGBColor(*color)
 s.notes_slide.notes_text_frame.text=f"Speaker note: {title}. Synthetic prototype; all risk outputs recommend human review."
r.save(Path(__file__).resolve().parents[1]/'submission/slides.pptx')
