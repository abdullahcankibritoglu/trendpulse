def prior_mean(values, window):
    result=[]
    for index in range(len(values)):
        result.append(None if index < window else sum(values[index-window:index])/window)
    return result


def interest(value, baseline):
    return None if baseline in (None, 0) else value / baseline
