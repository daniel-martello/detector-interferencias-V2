import numpy as np


def generate_anomalous_samples(X_train, n_samples=50, pad_ratio=0.5, method="uniform", noise_factor=3.0):
    n_features = X_train.shape[1]

    mins = X_train.min(axis=0)
    maxs = X_train.max(axis=0)
    means = X_train.mean(axis=0)
    stds = X_train.std(axis=0)

    if method == "uniform":
        pad = (maxs - mins) * pad_ratio
        low  = mins - pad
        high = maxs + pad
        X_rand = np.random.uniform(low, high, size=(n_samples, n_features))

    elif method == "gaussian":
        sigma = stds * noise_factor
        X_rand = np.random.randn(n_samples, n_features) * sigma + means

    else:
        raise ValueError("method debe ser 'uniform' o 'gaussian'")

    return X_rand


def test_random_samples(model, X_train, n_rand=50, pad_ratio=0.5, **gen_kwargs):
    X_rand = generate_anomalous_samples(X_train, n_samples=n_rand,
                                        pad_ratio=pad_ratio, **gen_kwargs)
    y_rand = model.predict(X_rand)
    n_anom = np.sum(y_rand == -1)
    print(f"\nDe {n_rand} muestras sintéticas ({gen_kwargs['method']}), "
          f"{n_anom} fueron marcadas ANÓMALAS:")
    for i, pred in enumerate(y_rand, 1):
        label = "ANÓMALO" if pred == -1 else "NORMAL"
        print(f"  Sample {i:02d}: {label}")