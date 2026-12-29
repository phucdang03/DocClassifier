const names = {
  high: "Nhiều loại căn cứ",
  medium: "Một loại căn cứ đạt ngưỡng",
  low: "Căn cứ yếu",
};
export function Confidence({ level }) {
  if (!names[level]) return null;
  return (
    <span
      className={"confidence " + level}
      title={
        level === "high"
          ? "Ít nhất hai loại căn cứ cùng gợi ý nhãn này"
          : level === "medium"
            ? "Một loại căn cứ đạt ngưỡng"
            : "Chỉ có một tín hiệu yếu, cần đối chiếu thủ công"
      }
    >
      {names[level]}
    </span>
  );
}
export function Abstention({ reason }) {
  return (
    <p>
      {reason === "weak"
        ? "Bằng chứng còn yếu. Hãy kiểm tra nội dung và chọn nhãn thủ công."
        : "Chưa đủ căn cứ để đề xuất nhãn."}
    </p>
  );
}
