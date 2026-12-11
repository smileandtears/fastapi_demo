"""把指定目录下的所有 .md 文件批量导入为文章。

用法：
    python backend/scripts/import_markdown.py [目录]

不传目录时，默认导入学习资料目录下的三篇数据库学习指南。
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.app.mongodb import get_db  # noqa: E402

DEFAULT_DIR = "C:/Users/Administrator/Desktop/Python/学习资料"


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(DEFAULT_DIR)
    if not folder.is_dir():
        print(f"目录不存在：{folder}")
        raise SystemExit(1)

    db = get_db()
    imported = 0
    for path in sorted(folder.glob("*.md")):
        title = path.stem
        if db.articles.find_one({"title": title}):
            print(f"跳过（已存在）：{title}")
            continue
        content = path.read_text(encoding="utf-8")
        db.articles.insert_one(
            {"title": title, "content": content, "created_at": datetime.now(timezone.utc)}
        )
        imported += 1
        print(f"导入成功：{title}（{len(content)} 字）")

    print(f"完成，共导入 {imported} 篇。")


if __name__ == "__main__":
    main()
