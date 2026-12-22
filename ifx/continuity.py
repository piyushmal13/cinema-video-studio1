"""Check consecutive decoded frames within a shot. Deliberate cuts are exempt."""
def check_frame(index, incoming, outgoing, across):
    # A bright or corrupt single frame followed by an immediate return.
    if min(incoming,outgoing)>12 and across<min(incoming,outgoing)*.22:
        raise ValueError(f'Isolated frame glitch at {index}')
