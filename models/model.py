import torch
import torch.nn as nn
import torch.nn.functional as F

class SimpleModel(nn.Module):
    def __init__(self):
        super(SimpleModel, self).__init__()
        self.fc1 = nn.Linear(784, 128) # Assuming MNIST-like input (28*28)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 10)  # 10 classes for classification

    def forward(self, x):
        x = x.view(-1, 784) # Flatten input
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return F.log_softmax(x, dim=1)

def get_model_weights(model):
    return {name: param.data.clone() for name, param in model.named_parameters()}

def set_model_weights(model, weights):
    model.load_state_dict(weights)

def get_model_parameters(model):
    return torch.cat([param.view(-1) for param in model.parameters()])

def set_model_parameters(model, parameters):
    offset = 0
    for param in model.parameters():
        size = param.numel()
        param.data.copy_(parameters[offset:offset + size].view(param.size()))
        offset += size

def evaluate_model(model, test_loader):
    model.eval()
    test_loss = 0
    correct = 0
    with torch.no_grad():
        for data, target in test_loader:
            output = model(data)
            test_loss += F.nll_loss(output, target, reduction='sum').item() # sum up batch loss
            pred = output.argmax(dim=1, keepdim=True) # get the index of the max log-probability
            correct += pred.eq(target.view_as(pred)).sum().item()

    test_loss /= len(test_loader.dataset)
    accuracy = 100. * correct / len(test_loader.dataset)
    return test_loss, accuracy
