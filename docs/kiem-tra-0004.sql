-- Chỉ đọc trên lược đồ 0004. Kết quả mong đợi là 0 dòng.
SELECT 'dataset_item_labels' AS source, i.id AS object_id, l.id AS label_id,
       d.label_set_id AS expected_set, l.label_set_id AS found_set
FROM dataset_item_labels il
JOIN labels l ON l.id = il.label_id
JOIN dataset_items i ON i.id = il.item_id
JOIN dataset_versions dv ON dv.id = i.dataset_version_id
JOIN datasets d ON d.id = dv.dataset_id
WHERE d.label_set_id <> l.label_set_id
UNION ALL
SELECT 'model_versions', m.id, NULL, d.label_set_id, m.label_set_id
FROM model_versions m
JOIN dataset_versions dv ON dv.id = m.dataset_version_id
JOIN datasets d ON d.id = dv.dataset_id
WHERE d.label_set_id <> m.label_set_id
UNION ALL
SELECT 'model_version_labels', m.id, l.id, m.label_set_id, l.label_set_id
FROM model_version_labels ml
JOIN model_versions m ON m.id = ml.model_version_id
JOIN labels l ON l.id = ml.label_id
WHERE m.label_set_id <> l.label_set_id;
