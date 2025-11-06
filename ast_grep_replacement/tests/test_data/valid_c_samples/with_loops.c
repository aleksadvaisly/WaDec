void process_array() {
    int arr[10];
    for(int i = 0; i < 10; i++) {
        arr[i] = i * 2;
    }
    
    int j = 0;
    while(j < 10) {
        printf("%d ", arr[j]);
        j++;
    }
}