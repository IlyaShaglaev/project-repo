from src.agent import predict


def baseline(claim, paper, trace):
    return predict("baseline", claim, paper, trace)
