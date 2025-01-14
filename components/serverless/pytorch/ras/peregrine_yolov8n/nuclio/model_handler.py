from ultralytics import YOLO

class ModelHandler:
    def __init__(self, labels, debug=False):
        self.model = YOLO('/opt/nuclio/weights/peregrine_nano_13JAN25.pt')
        self.labels = labels
        self.debug = debug
        print(f'model info: {self.model.info()}')
        print(f'Debugging mode: {self.debug}')

    def infer(self, image, threshold):
        preds = self.model.predict(image, conf=threshold)

        results = []
        for pred in preds[0]:
            confidence = float(pred.boxes.conf)
            if confidence >= threshold:
                # must be in this format
                res = {
                	'confidence': confidence,
                	'label': self.labels.get(int(pred.boxes.cls), "unknown"),
                	'points': pred.boxes.xyxy.tolist()[0],
                	'type': 'rectangle',
                }
                if self.debug: print(f'output: {res}')
                results.append(res)
       
        return results
