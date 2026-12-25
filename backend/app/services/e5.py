"""Offline, CPU-only multilingual-e5-small. No model downloads at runtime."""

from hashlib import file_digest

MODEL = "multilingual-e5-small:614241f6:passage-v1"
HASHES = {
    "model.onnx": "ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}


def load(folder):
    for filename, expected in HASHES.items():
        with (folder / filename).open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError("E5 checksum mismatch")
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    tokenizer.enable_truncation(max_length=512)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(
        str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"]
    )

    def embed(batch):
        enc = tokenizer.encode_batch(batch)
        ids = np.array([x.ids for x in enc])
        mask = np.array([x.attention_mask for x in enc])
        output = session.run(
            None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        )[0]
        vec = (output * mask[:, :, None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        return vec / np.linalg.norm(vec, axis=1, keepdims=True)

    return embed
