#!/usr/bin/env python3
"""Inset the selected movie focus outline without changing catalogue layout."""
from pathlib import Path
p = Path("native-source/InterFlashTV-OwnTV/app/src/main/java/tv/own/owntv/features/shell/components/CinemaCategoryRows.kt")
s = p.read_text(encoding="utf-8")
old = """.border(if (selected) (if (cleanMovieCards) 4 else 3).mpx else 0.mpx, if (selected) Color.White else Color.Transparent, shape)"""
new = """.drawWithContent {
                                            drawContent()
                                            if (selected) {
                                                val thickness = (if (cleanMovieCards) 4 else 3).mpx.toPx()
                                                val inset = thickness / 2f + 2f
                                                drawRoundRect(
                                                    color = Color.White,
                                                    topLeft = androidx.compose.ui.geometry.Offset(inset, inset),
                                                    size = androidx.compose.ui.geometry.Size(
                                                        (size.width - inset * 2).coerceAtLeast(0f),
                                                        (size.height - inset * 2).coerceAtLeast(0f)
                                                    ),
                                                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(12.mpx.toPx()),
                                                    style = androidx.compose.ui.graphics.drawscope.Stroke(width = thickness)
                                                )
                                            }
                                        }"""
assert s.count(old) == 1, f"Expected one movie focus border, got {s.count(old)}"
p.write_text(s.replace(old,new),encoding="utf-8")
print("Focus frame inset inside existing card; row positions and poster sizes unchanged.")
