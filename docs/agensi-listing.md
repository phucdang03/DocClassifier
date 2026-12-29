# Agensi listing draft · DocClassifier

## Name

DocClassifier Document Label Preview

## Summary

Review up to three suggested labels per TXT, DOCX or text PDF in a local folder, see uncertain matches and get a JSON inventory before you organize any files.

## What it does

- Scan one folder of up to 100 supported document names.
- Rank your labels by word and phrase overlap with each document.
- Flag unreadable, incomplete and unmatched files for human review.
- Return a table or JSON inventory without changing the documents.

## Who it helps

- Office coordinators can triage a mixed inbox. Try “Check this folder for lease agreements, invoices and receipts.”
- Vietnamese-speaking students can sort study material. Try “Gợi ý nhãn Học bổng, Hợp đồng và Học phí cho thư mục này.”

## About this skill

A folder full of vague filenames makes it hard to decide what to read first. Pick a set of labels you already use and see which documents contain matching words.

### How it works

Choose a trusted folder accessible to your local agent. Supply labels in the language of the documents. The script reads text, compares it with those labels and returns up to three suggestions per file. Review the suggestions in chat before doing your own filing.

### Frameworks and tools

Python runs in the agent session. TXT works with the standard library. PDF and DOCX use optional readers. No DocClassifier account, API key or paid tool call is required by the script.

### Why use this instead of prompting each time?

One command applies the same scoring rule across the folder. You can review exceptions separately and use the same JSON fields each time. The script omits document passages from its output.

### Use cases

Triage a week of incoming contracts, check which records mention a scholarship or identify documents with no matching label.

### Optional topic matching

Supply synonyms like BHYT for Bảo hiểm to keep the same label across different wording. If you already have the verified multilingual E5 model locally, you can request semantic matching for broad topics. It reads up to 3,600 characters per file and may leave uncertain files unlabelled. The model is not bundled or downloaded.

### Known limitations

Default phrase matching allows missing accents for multi-word labels. Ask for overlap mode to see partial matches, which can be less relevant. Scores measure word overlap. A high score can still be wrong, and synonyms may be missed. No optical character recognition, translation, model training, label writes or file moves. Use meaningful words. Numeric codes and single-character labels are unsuitable. The preview reads one folder level, up to 2,000 entries, 100 supported filenames, 10 MiB per file, 50 PDF pages and 24,000 characters. TXT must be UTF-8 or UTF-16 with a byte order mark for UTF-16.

## Technical details and permissions

Requires one item per field in the submission form.

- Python 3.12
- Optional semantic mode only — local multilingual-e5-small ONNX revision 614241f6, numpy, tokenizers and onnxruntime
- pypdf for PDF, tested with 7.4.0
- python-docx for DOCX, tested with 1.2.0

The agent must support local execution of a temporary Python file and read access to the selected directory. The script prints JSON to stdout. There are no external service integrations, Agensi tool dependencies or document writes. The agent creates and removes its own temporary script. Filenames, labels and scores may be processed and retained by the agent provider. Do not use for confidential materials without permission.

## See it in action

“Preview the files in my sample inbox. Use the labels Học bổng and Hợp đồng. Return JSON and leave the documents unchanged.”

These synthetic examples use two short Vietnamese documents. The first describes a rental contract and the second describes a scholarship. Both files were read in full. The complete script output follows.

~~~json
{
  "mode": "preview",
  "method": "tfidf_cosine",
  "match": "phrase",
  "items": [
    {
      "file": "contract.txt",
      "status": "suggested",
      "partial": false,
      "suggestions": [
        {
          "name": "Hợp đồng",
          "similarity": 0.4035
        }
      ]
    },
    {
      "file": "scholarship.txt",
      "status": "suggested",
      "partial": false,
      "suggestions": [
        {
          "name": "Học bổng",
          "similarity": 0.4156
        }
      ]
    }
  ]
}
~~~

## FAQ

**Can I use it with scans?** Image-only pages require a separate OCR step. Review any partial results before relying on them.

**Will it reorganize my drive?** No. It returns suggestions in the conversation. You decide what to keep.

**Can I use a remote agent?** Only when the session has authorized access to the selected folder and can run Python. A cloud session cannot automatically see a personal computer's drive.

## Seller notes · keep out of the public description

Suggested categories — Productivity, Business & Operations, Data & Databases. Tags — document classification, multi-label, folder triage, Vietnamese, JSON. Confirm name availability, category choices, pricing, distribution rights and seller eligibility before submission. The demo shows script output on synthetic files. It does not establish marketplace approval or classification accuracy.
