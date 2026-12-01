# Model deteksi CCTV

`tiny-yolov3-11.onnx` adalah model Tiny YOLOv3 dari ONNX Model Zoo,
lisensi Apache-2.0 (lihat `APACHE-2.0.txt`).

- Sumber: <https://github.com/onnx/models/tree/main/validated/vision/object_detection_segmentation/tiny-yolov3>
- SHA-256: `f715cc2d99740d22d312777e20d9de2b2ecdc250155be8fd3752ce7e8b823521`
- Input: `input_1` (1,3,H,W) float32 0–1, `image_shape` (1,2) = [[H,W]]
- Output: NMS bawaan (`yolonms_layer_1`, `:1`, `:2`)

Berkas `.onnx` tidak disimpan di git. Unduh dengan:

```sh
sh modules/cctv/models/fetch.sh
```

Build Docker memanggil skrip ini setelah `COPY . .`.
