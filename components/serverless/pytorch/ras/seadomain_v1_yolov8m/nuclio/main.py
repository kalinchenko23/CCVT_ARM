import io, base64, json, yaml
from PIL import Image
from model_handler import ModelHandler

# Initialize your model
def init_context(context):
	context.logger.info('Init context...  0%')
 
	# Read labels
	with open("/opt/nuclio/function-gpu.yaml", 'rb') as function_file:
		functionconfig = yaml.safe_load(function_file)
		print('functionconfig: ', functionconfig)
	labels_spec = functionconfig['metadata']['annotations']['spec']
	print('label_spec: ', labels_spec)
	labels = {item['id']: item['name'] for item in json.loads(labels_spec)}
	debug = functionconfig['spec']['debug']
    # Read the ATR Model
	model = ModelHandler(labels, debug)
	context.user_data.model = model
 
	context.logger.info('Init context...100%')

# Inference endpoint
def handler(context, event):
	context.logger.info('Run SeaDomain_v1 YOLO v8 medium model')
	data = event.body
	buf = io.BytesIO(base64.b64decode(data["image"]))
	threshold = float(data.get("threshold", 0.5))
	image = Image.open(buf)

	results = context.user_data.model.infer(image, threshold)

	return context.Response(body=json.dumps(results), headers={},
		content_type='application/json', status_code=200)
