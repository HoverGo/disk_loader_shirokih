# Готовые демонстрационные образы

Собраны скриптами `scripts/make_demo_images.py` и `scripts/build_ntfs_demo.py`.  
Исходные файлы для наполнения: `samples/payload/` (`readme.txt`, `info.txt`, `data.bin`).

| Файл | Размер | ФС | Содержимое |
|------|--------|----|------------|
| `demo_floppy.img` | 1 474 560 байт (1.44 МБ) | FAT12 | `readme.txt`, `info.txt` |
| `demo_cd.iso` | 65 536 байт | ISO 9660 + Joliet | `readme.txt`, `info.txt` |
| `demo_fat.vhd` | 16 777 728 байт (~16 МБ) | FAT (VHD fixed) | `readme.txt`, `info.txt`, `data.bin` |
| `demo_ntfs.vhd` | 33 554 944 байт (~32 МБ) | NTFS (VHD fixed, MBR 0x07) | `readme.txt`, `info.txt`, `data.bin` |

## Примечания

- Метки томов при сборке: `DEMOFLP` / `DEMOCD` / `DEMOFAT` / `DEMONTFS`.
- Если рядом есть `demo_ntfs.READY.txt` — NTFS отформатирован и файлы записаны (через WSL `mkntfs` + `ntfscp`).
- Если вместо READY есть `demo_ntfs.README.txt` — том отформатирован, но файлы внутрь не попали; R/W — через админа Windows или Linux (см. `docs/DEMO.md`, `docs/VIRTUALBOX.md`).
- Каталог `.ntfs_work/` — временный, в git не коммитится.

## Использование в GUI

См. пошаговый сценарий: [docs/DEMO.md](../../docs/DEMO.md).
