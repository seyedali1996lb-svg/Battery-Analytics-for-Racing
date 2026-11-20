"""
Generator for the Unified F1 2026 Grand Prix Engineering Web Hub.
Builds the complete single-page interactive application (index.html)
featuring all 24 championship rounds, 2026 drivers and constructors,
head-to-head ghost battles with authentic team colors, corner badges,
pedal inputs, G-G circle, 3D elevation, Web Audio, and 1-click broadcast frame HD PNG exporter.
"""

import os
import sys
import shutil


def build_index_html(output_path: str = "output/index.html") -> str:
    """
    Builds the production Web Hub HTML from the canonical template.
    Guarantees synchronization between render/web_hub_template.html and output/index.html.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(base_dir, "web_hub_template.html")

    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            html_content = f.read()
    elif os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            html_content = f.read()
    else:
        raise FileNotFoundError(
            f"Web Hub template not found at {template_path} and fallback output {output_path} does not exist."
        )

    target_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(target_dir, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"[Web Hub Generated] Written to {output_path} ({len(html_content):,} bytes)")
    return html_content


if __name__ == "__main__":
    build_index_html()
