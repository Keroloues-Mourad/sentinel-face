import nist_sp800_22_cell as N
N.N_SEQ=3; N.N_SEQ_TEMPLATE=2
N.SOURCES=[
 ("S1 AES-256-CTR keystream (projection-matrix PRNG)", N.gen_aes_keystream, N.N_BITS, 3),
 ("S2 HKDF-SHA256 matrix seeds", N.gen_hkdf_seeds, N.N_BITS, 3),
 ("S3 salts (os.urandom, 16 bytes)", N.gen_salts, N.N_BITS, 3),
 ("S4 protected-template sign bits", N.gen_template_bits, N.N_BITS_TEMPLATE, 2),
]
N.run_nist()
