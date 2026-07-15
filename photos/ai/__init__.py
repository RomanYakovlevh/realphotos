from .verifier import SigLip2Verifier, MultiSourceImageVerifier, StableDiffusionImageVerifier
from .ela_verifier import ELAVerifier
from .prnu_verifier import PrnuVerifier
from .realphotos_cnn_verifier import RpCnnVerifier

_siglip2_instance = None
_multisource_instance = None
_stablediff_instance = None
_ela_instance = None
_prnu_instance = None
_rpcnn_instance = None

# Example format:
# class ExampleVerifier:
#     def __init__(self):
#         self.name = "test_verifier"
#       
#     def predict(self):
#         score = 20
#         label = "ai"
#         return label, score


def get_siglip2_verifier():
    global _siglip2_instance
    if _siglip2_instance is None:
        _siglip2_instance = SigLip2Verifier()
    return _siglip2_instance

def get_multisource_ai_verifier():
    global _multisource_instance
    if _multisource_instance is None:
        _multisource_instance = MultiSourceImageVerifier()
    return _multisource_instance

def get_stable_diffusion_verifier():
    global _stablediff_instance
    if _stablediff_instance is None:
        _stablediff_instance = StableDiffusionImageVerifier()
    return _stablediff_instance

def get_ela_verifier():
    global _ela_instance
    if _ela_instance is None:
        _ela_instance = ELAVerifier()
    return _ela_instance

def get_prnu_verifier():
    global _prnu_instance
    if _prnu_instance is None:
        _prnu_instance = PrnuVerifier()
    return _prnu_instance

def get_rpcnn_verifier():
    global _rpcnn_instance
    if _rpcnn_instance is None:
        _rpcnn_instance = RpCnnVerifier()
    return _rpcnn_instance

def get_all_image_verifiers():
    verifiers = {}
    
    # verifiers['test_verifier'] = ExampleVerifier()

    verifiers['siglip2_analyzer'] = get_siglip2_verifier()
    verifiers['multisource_ai_detector'] = get_multisource_ai_verifier()
    verifiers['stable_diffusion_detector'] = get_stable_diffusion_verifier()
    verifiers['ela_cnn_analyzer'] = get_ela_verifier()
    verifiers['realphotos_cnn_verifier'] = get_rpcnn_verifier()
    # verifiers['prnu_detection_algorithm'] = get_prnu_verifier()
    
    return verifiers
