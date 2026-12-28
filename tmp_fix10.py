from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")

def set_text(p, new):
    if p.runs:
        p.runs[0].text = new
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.text = new

old_method = ("S4 is included as a validation of the binarised protected representation: "
              "a 512-dimensional normalized embedding is transformed with a fresh key-dependent "
              "orthogonal matrix, and the sign of each component is retained; the resulting sign "
              "stream should be indistinguishable from fair coin flips if the transformation does "
              "not preserve exploitable structure in the embedding.")
new_method = ("S4 is included as a controlled validation of the binarisation stage. For each sequence, "
              "512-dimensional vectors drawn from an isotropic standard normal distribution are "
              "transformed with a fresh key-dependent orthogonal matrix, and the sign of each component "
              "is retained. Because an orthogonal transform preserves isotropy, this construction is "
              "expected to yield unbiased sign bits; the test therefore verifies that the projection "
              "and binarisation implementation introduces no statistical defect. Sign bits extracted "
              "from real face embeddings are not isotropic, so their statistics depend on the dataset "
              "and are not covered by this controlled check.")

old_disc = ("The sign-bit stream of the protected template also passes all tests, which is consistent "
            "with the intended behaviour of the orthogonal projection: the transformation preserves "
            "cosine similarity while distributing the protected representation across the feature space.")
new_disc = ("The sign-bit stream of the protected template also passes all tests, as expected for an "
            "orthogonal transform applied to isotropic inputs. This confirms that the projection and "
            "binarisation code path introduces no detectable statistical bias, although it should be "
            "read as an implementation-level validation rather than as a claim about sign bits extracted "
            "from real, non-isotropic face embeddings.")

n=0
for p in doc.paragraphs:
    if old_method in p.text:
        set_text(p, p.text.replace(old_method, new_method)); n+=1
    if old_disc in p.text:
        set_text(p, p.text.replace(old_disc, new_disc)); n+=1
doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("edited", n)
